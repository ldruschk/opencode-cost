# AI Changelog

## 2026-04-28 — ALL MODELS row now shows cache cost columns

- Added `cost_miss`, `cost_mixed`, `cost_hit` accumulators to the grand total in `print_report()`
- ALL MODELS summary row now displays the three cache-cost scenarios (miss/75%hit/hit) like individual model rows
- Updated README sample output to reflect populated columns

## 2026-04-28 — Added MiniMax-M2.7 support

- Added MiniMax-M2.7 to the model query list (`opencode-go/minimax-m2.7`)
- Added MiniMax pricing: $0.30/M input (miss), $0.06/M input (hit), $1.20/M output
- Generalized column labels from "DS miss/hit" to "Miss/Hit" to be model-agnostic
- Generalized footer to show both DeepSeek and MiniMax pricing tables separately
- Generalized context caching notes to mention both providers
- Pricing sourced from platform.minimax.io/docs/guides/pricing-paygo

## 2026-04-27 — Initial project setup

- Created `uv`-managed Python project with `pyproject.toml` under `src/opencode_usage/` layout
- Discovered that opencode stores usage data in a SQLite database at `~/.local/share/opencode/opencode.db` and exposes it via `opencode db` with `--format json`
- Queried the `message` table's `data` JSON column for per-message token counts, model ID, provider ID, cost, and timestamps
- Verified that opencode tracks two DeepSeek models: `opencode-go/deepseek-v4-flash` and `opencode-go/deepseek-v4-pro`
- Fetched official DeepSeek API pricing from api-docs.deepseek.com for both models
- Implemented `opencode-cost` CLI with `--days`, `--cache-hit-rate` flags
- Shows daily usage table with tokens and three cost scenarios: all cache-miss, mixed at cache-hit rate, all cache-hit
- Context caching explanation: 75% default cache-hit rate is a general estimate for multi-turn agent conversations, not derived from opencode's `cache_read` field (which doesn't map cleanly to DeepSeek's `prompt_cache_hit_tokens`)
- Key finding: opencode-go provider charges ~5-13x more than DeepSeek direct API pricing
