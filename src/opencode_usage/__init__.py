import json
import subprocess
import sys
from datetime import UTC, datetime
from typing import Any

MODEL_PRICING = {
    "deepseek-v4-flash": {
        "cache_miss": 0.14,
        "cache_hit": 0.0028,
        "output": 0.28,
    },
    "deepseek-v4-pro": {
        "cache_miss": 0.435,
        "cache_hit": 0.003625,
        "output": 0.87,
    },
    "minimax-m2.7": {
        "cache_miss": 0.30,
        "cache_hit": 0.06,
        "output": 1.20,
    },
}

DEFAULT_HIT_RATE = 0.75


def run_opencode_query(sql: str) -> list[dict[str, Any]]:
    result = subprocess.run(
        ["opencode", "db", sql, "--format", "json"],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def fetch_daily_usage(
    models: list[tuple[str, str]], days: int = 30
) -> list[dict[str, Any]]:
    cutoff = ((datetime.now(UTC).timestamp() - days * 86400) * 1000) if days else 0

    conditions = []
    for provider, model in models:
        conditions.append(
            f"(json_extract(data, '$.providerID') = '{provider}' "
            f"AND json_extract(data, '$.modelID') = '{model}')"
        )

    where = [
        f"({' OR '.join(conditions)})",
        "json_extract(data, '$.tokens') IS NOT NULL",
    ]
    if days:
        where.append(f"json_extract(data, '$.time.created') >= {cutoff}")

    query = f"""
        SELECT
            json_extract(data, '$.providerID') || '/' || json_extract(data, '$.modelID') AS model,
            date(json_extract(data, '$.time.created') / 1000, 'unixepoch') AS day,
            COUNT(*) AS messages,
            CAST(SUM(json_extract(data, '$.tokens.input')) AS INTEGER) AS input_tokens,
            CAST(SUM(json_extract(data, '$.tokens.output')) AS INTEGER) AS output_tokens,
            CAST(SUM(json_extract(data, '$.tokens.cache.read')) AS INTEGER) AS cache_read_tokens,
            CAST(SUM(COALESCE(json_extract(data, '$.cost'), 0)) AS REAL) AS opencode_cost
        FROM message
        WHERE {' AND '.join(where)}
        GROUP BY model, day
        ORDER BY day, model
    """
    return run_opencode_query(query)


def calc_api_cost(
    model_id: str, input_tokens: int, output_tokens: int, cache_read: int,
    cache_hit_rate: float | None = None,
) -> dict[str, float]:
    prices = MODEL_PRICING.get(model_id, MODEL_PRICING["deepseek-v4-flash"])
    im = input_tokens / 1_000_000
    om = output_tokens / 1_000_000

    cost_miss = im * prices["cache_miss"] + om * prices["output"]
    cost_hit = im * prices["cache_hit"] + om * prices["output"]

    if cache_hit_rate is not None:
        effective_input_price = (
            cache_hit_rate * prices["cache_hit"]
            + (1 - cache_hit_rate) * prices["cache_miss"]
        )
        cost_mixed = im * effective_input_price + om * prices["output"]
    else:
        cost_mixed = None

    return {
        "all_cache_miss": round(cost_miss, 4),
        "all_cache_hit": round(cost_hit, 4),
        "mixed": round(cost_mixed, 4) if cost_mixed is not None else None,
    }


def fmt(n: int | float) -> str:
    if isinstance(n, float):
        n = round(n)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def print_report(rows: list[dict[str, Any]], cache_hit_rate: float) -> None:
    mixed_label = f"{cache_hit_rate:.0%}hit"
    sep = "-" * 148
    hdr = (
        f"{'Model':<32} {'Day':<12} {'Msgs':>5} {'Input':>10} {'Output':>10} "
        f"{'OC cost':>9} {'Miss':>9} {mixed_label:>9} {'Hit':>9}"
    )

    print()
    print(sep)
    print(hdr)
    print(sep)

    model_totals: dict[str, dict[str, float | int]] = {}
    grand = {"messages": 0, "input_tokens": 0, "output_tokens": 0,
             "cache_read_tokens": 0, "opencode_cost": 0,
             "cost_miss": 0, "cost_mixed": 0, "cost_hit": 0}

    for r in rows:
        model_id = r["model"].split("/")[1]
        costs = calc_api_cost(
            model_id, int(r["input_tokens"]), int(r["output_tokens"]),
            int(r["cache_read_tokens"]), cache_hit_rate,
        )

        if r["model"] not in model_totals:
            model_totals[r["model"]] = {
                "messages": 0, "input_tokens": 0, "output_tokens": 0,
                "cache_read_tokens": 0, "opencode_cost": 0,
                "cost_miss": 0, "cost_mixed": 0, "cost_hit": 0,
            }

        mt = model_totals[r["model"]]
        mt["messages"] += int(r["messages"])
        mt["input_tokens"] += int(r["input_tokens"])
        mt["output_tokens"] += int(r["output_tokens"])
        mt["cache_read_tokens"] += int(r["cache_read_tokens"])
        mt["opencode_cost"] += r["opencode_cost"]
        mt["cost_miss"] += costs["all_cache_miss"]
        mt["cost_mixed"] += costs["mixed"]
        mt["cost_hit"] += costs["all_cache_hit"]

        grand["messages"] += int(r["messages"])
        grand["input_tokens"] += int(r["input_tokens"])
        grand["output_tokens"] += int(r["output_tokens"])
        grand["cache_read_tokens"] += int(r["cache_read_tokens"])
        grand["opencode_cost"] += r["opencode_cost"]
        grand["cost_miss"] += costs["all_cache_miss"]
        grand["cost_mixed"] += costs["mixed"]
        grand["cost_hit"] += costs["all_cache_hit"]

        print(
            f"{r['model']:<32} {r['day']:<12} {r['messages']:>5} "
            f"{fmt(int(r['input_tokens'])):>10} {fmt(int(r['output_tokens'])):>10} "
            f"${float(r['opencode_cost']):>7.4f} ${costs['all_cache_miss']:>7.4f} "
            f"${costs['mixed']:>7.4f} ${costs['all_cache_hit']:>7.4f}"
        )

    for m, mt in model_totals.items():
        print(sep)
        model_id = m.split("/")[1]
        costs = calc_api_cost(
            model_id, int(mt["input_tokens"]), int(mt["output_tokens"]),
            int(mt["cache_read_tokens"]), cache_hit_rate,
        )
        print(
            f"{m:<32} {'TOTAL':<12} {mt['messages']:>5} "
            f"{fmt(int(mt['input_tokens'])):>10} {fmt(int(mt['output_tokens'])):>10} "
            f"${float(mt['opencode_cost']):>7.4f} ${costs['all_cache_miss']:>7.4f} "
            f"${costs['mixed']:>7.4f} ${costs['all_cache_hit']:>7.4f}"
        )

    print(sep)
    print(
        f"{'ALL MODELS':<32} {'TOTAL':<12} {grand['messages']:>5} "
        f"{fmt(int(grand['input_tokens'])):>10} {fmt(int(grand['output_tokens'])):>10} "
        f"${float(grand['opencode_cost']):>7.4f} ${grand['cost_miss']:>7.4f} "
        f"${grand['cost_mixed']:>7.4f} ${grand['cost_hit']:>7.4f}"
    )
    print(sep)
    print()

    for provider_label, models_group in (("DeepSeek", ["deepseek-v4-flash", "deepseek-v4-pro"]),
                                          ("MiniMax", ["minimax-m2.7"])):
        print(f"{provider_label} API pricing (per 1M tokens):")
        print()
        for model_id in models_group:
            if model_id not in MODEL_PRICING:
                continue
            prices = MODEL_PRICING[model_id]
            effective_input = (
                cache_hit_rate * prices["cache_hit"]
                + (1 - cache_hit_rate) * prices["cache_miss"]
            )
            print(f"  {model_id}:")
            print(f"    Input (cache miss): ${prices['cache_miss']}")
            print(f"    Input (cache hit):  ${prices['cache_hit']}")
            print(f"    Output:             ${prices['output']}")
            print(f"    Effective (at {cache_hit_rate:.0%} hit): ${round(effective_input, 6)}")
        print()
    print("Cost columns:")
    print("  Miss = all input at cache-miss rate (worst case)")
    print(f"  {cache_hit_rate:.0%}hit = input at {cache_hit_rate:.0%} cache-hit rate (typical for agents)")
    print("  Hit  = all input at cache-hit rate (best case)")
    print()

    print("Context caching notes:")
    print("  DeepSeek and MiniMax automatically cache conversation prefixes. In")
    print("  multi-turn agent sessions, the system prompt + conversation history")
    print("  becomes a cached prefix unit after 1-2 turns. Typical cache-hit rates:")
    print("    0%:  first message in a session (nothing cached yet)")
    print("    60-80%:  after several turns (system + history cached, only new")
    print("             input and recent context miss)")
    print("    90%+:  very long sessions with stable conversation history")
    print("  The default mix rate of 75% reflects a reasonable average across")
    print("  agent sessions with varying lengths.")
    print()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Calculate API cost from opencode usage stats for DeepSeek and MiniMax"
    )
    parser.add_argument("--days", type=int, default=30,
                        help="Days to look back (0 = all time, default: 30)")
    parser.add_argument("--cache-hit-rate", type=float, default=DEFAULT_HIT_RATE,
                        help=f"Assumed cache hit rate (default: {DEFAULT_HIT_RATE})")
    args = parser.parse_args()

    models = [
        ("opencode-go", "deepseek-v4-flash"),
        ("opencode-go", "deepseek-v4-pro"),
        ("opencode-go", "minimax-m2.7"),
    ]

    rows = fetch_daily_usage(models, args.days)
    if not rows:
        print("No usage data found for the specified models.")
        sys.exit(0)

    print_report(rows, args.cache_hit_rate)
