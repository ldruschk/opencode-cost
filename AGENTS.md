# opencode-cost

Calculate actual DeepSeek API cost from opencode usage data.

## Commands

- `uv run opencode-cost` — show cost for last 30 days
- `uv run opencode-cost --days 0` — all time
- `uv run opencode-cost --days 7` — last 7 days
- `uv run opencode-cost --cache-hit-rate 0.8` — adjust assumed cache hit rate

## Behavior

- Queries opencode's local SQLite database via `opencode db` for per-model token usage
- Queries both `opencode-go/deepseek-v4-flash` and `opencode-go/deepseek-v4-pro`
- Fetches opencode's reported cost (what opencode-go charges) alongside DeepSeek direct API pricing
- Shows three cost scenarios: all cache-miss (worst case), mixed at given cache-hit rate (typical), all cache-hit (best case)
- Pricing source: api-docs.deepseek.com

## Pricing

| Model | Cache miss | Cache hit | Output | Effective at 75% hit |
|---|---|---|---|---|
| deepseek-v4-flash | $0.14/M | $0.0028/M | $0.28/M | $0.0371/M |
| deepseek-v4-pro | $0.435/M | $0.003625/M | $0.87/M | $0.1115/M |

Note: v4-pro prices are limited-time 75% off (valid until 2026-05-05 15:59 UTC). 
The cache-hit rate default of 75% is a **general estimate** for multi-turn agent conversations, 
not derived from opencode's `cache_read` field (which uses a different metric).

## Project structure

```
opencode-cost/
├── pyproject.toml          # uv-managed Python project
├── src/opencode_usage/
│   └── __init__.py         # main script
├── AGENTS.md
└── AI-CHANGELOG.md
```

Dependencies: none (stdlib only). Requires `opencode` CLI with SQLite database populated.
