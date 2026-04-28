# opencode-cost

Calculate actual API cost from opencode usage data for DeepSeek and MiniMax.

Queries opencode's local SQLite database for per-model token usage and compares what opencode-go charges against what direct API pricing would cost for both providers.

## Usage

```bash
uv run opencode-cost               # last 30 days
uv run opencode-cost --days 0      # all time
uv run opencode-cost --days 7      # last 7 days
uv run opencode-cost --cache-hit-rate 0.8   # adjust assumed cache hit rate
```

## Sample output

Shows daily token usage with three cost scenarios per model:

```
----------------------------------------------------------------------------------------------------------------------------------------------------
Model                            Day           Msgs      Input     Output   OC cost      Miss    75%hit       Hit
----------------------------------------------------------------------------------------------------------------------------------------------------
opencode-go/minimax-m2.7         2026-04-23     553      1.61M     143.8K $ 2.4050 $ 0.6555 $ 0.3657 $ 0.2691
opencode-go/deepseek-v4-flash    2026-04-25      70     408.1K      24.4K $ 0.1732 $ 0.0640 $ 0.0220 $ 0.0080
opencode-go/deepseek-v4-pro      2026-04-25      23     146.9K      18.4K $ 0.4785 $ 0.0799 $ 0.0323 $ 0.0165
...
----------------------------------------------------------------------------------------------------------------------------------------------------
ALL MODELS                       TOTAL         3131      7.78M     726.3K $ 7.1046 $ 2.0200 $ 0.9900 $ 0.6300
----------------------------------------------------------------------------------------------------------------------------------------------------
```

| Scenario | Cost (DeepSeek) | Cost (MiniMax) |
|---|---|---|
| OpenCode (current provider) | $2.91 | $4.19 |
| Direct API (all cache miss) | $0.89 | $1.13 |
| Direct API (75% cache hit) | $0.34 | $0.65 |
| Direct API (all cache hit) | $0.15 | $0.48 |

## Requirements

- Python 3.12+
- `opencode` CLI installed with usage history in its SQLite database

No external Python dependencies (stdlib only).

## Hardcoded values

All values below are hardcoded in `src/opencode_usage/__init__.py`. Nothing is fetched dynamically.

### Pricing

The `MODEL_PRICING` dict (line 7) contains per-token pricing from [api-docs.deepseek.com](https://api-docs.deepseek.com/quick_start/pricing) and [platform.minimax.io](https://platform.minimax.io/docs/guides/pricing-paygo). These are hardcoded because there is no public pricing API.

To update: edit the values in `MODEL_PRICING` and run the script again.

Current values:

| Model | Cache miss | Cache hit | Output |
|---|---|---|---|
| deepseek-v4-flash | $0.14/M | $0.0028/M | $0.28/M |
| deepseek-v4-pro | $0.435/M | $0.003625/M | $0.87/M |
| minimax-m2.7 | $0.30/M | $0.06/M | $1.20/M |

Note: DeepSeek v4-pro prices are a limited-time 75% discount valid until 2026-05-05 15:59 UTC. After that date, update them to the standard rates ($1.74/M miss, $0.0145/M hit, $3.48/M output).

### Models queried

The `models` list in `main()` (line 235) specifies which `(provider, model)` pairs to query. Currently queries `opencode-go/deepseek-v4-flash`, `opencode-go/deepseek-v4-pro`, and `opencode-go/minimax-m2.7`. To add or remove models, edit this list.

### Default cache hit rate

`DEFAULT_HIT_RATE = 0.75` (line 25). Override at runtime with `--cache-hit-rate`.

### SQL schema assumptions

The script assumes opencode's database has a `message` table with a `data` TEXT column containing JSON with fields at paths `$.tokens.input`, `$.tokens.output`, `$.tokens.cache.read`, `$.cost`, `$.modelID`, `$.providerID`, and `$.time.created`. These match opencode's current schema but could change in a future version.

## Disclaimer

This project was entirely **vibe-coded** using the very tool it analyzes (opencode). It is **untested and unverified**. The `cache_read` field in opencode's telemetry does not map cleanly to provider prompt-cache billing metrics, so the cache-hit rate is a configurable assumption, not a calculation. Use the output as a rough estimate, not an invoice.
