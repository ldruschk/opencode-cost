# AI Changelog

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
