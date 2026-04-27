# opencode-cost

Calculate actual DeepSeek API cost from opencode usage data.

Queries opencode's local SQLite database for per-model token usage and compares what opencode-go charges against what DeepSeek's direct API would cost.

## Usage

```bash
uv run opencode-cost               # last 30 days
uv run opencode-cost --days 0      # all time
uv run opencode-cost --days 7      # last 7 days
uv run opencode-cost --cache-hit-rate 0.8   # adjust assumed cache hit rate
```

## Sample output

Shows daily token usage with three cost scenarios:

| Scenario | Cost |
|---|---|
| OpenCode (current provider) | $2.13 |
| DeepSeek API (all cache miss) | $0.37 |
| DeepSeek API (75% cache hit) | $0.16 |
| DeepSeek API (all cache hit) | $0.09 |

## Requirements

- Python 3.12+
- `opencode` CLI installed with usage history in its SQLite database

No external Python dependencies (stdlib only).

## Hardcoded values

All values below are hardcoded in `src/opencode_usage/__init__.py`. Nothing is fetched dynamically.

### Pricing

The `MODEL_PRICING` dict (line 7) contains per-token pricing from [api-docs.deepseek.com](https://api-docs.deepseek.com/quick_start/pricing). These are hardcoded because there is no public pricing API.

To update: edit the values in `MODEL_PRICING` and run the script again.

Current values:

| Model | Cache miss | Cache hit | Output |
|---|---|---|---|
| deepseek-v4-flash | $0.14/M | $0.0028/M | $0.28/M |
| deepseek-v4-pro | $0.435/M | $0.003625/M | $0.87/M |

Note: v4-pro prices are a limited-time 75% discount valid until 2026-05-05 15:59 UTC. After that date, update them to the standard rates ($1.74/M miss, $0.0145/M hit, $3.48/M output).

### Models queried

The `models` list in `main()` (line 225) specifies which `(provider, model)` pairs to query. Currently queries `opencode-go/deepseek-v4-flash` and `opencode-go/deepseek-v4-pro`. To add or remove models, edit this list.

### Default cache hit rate

`DEFAULT_HIT_RATE = 0.75` (line 20). Override at runtime with `--cache-hit-rate`.

### SQL schema assumptions

The script assumes opencode's database has a `message` table with a `data` TEXT column containing JSON with fields at paths `$.tokens.input`, `$.tokens.output`, `$.tokens.cache.read`, `$.cost`, `$.modelID`, `$.providerID`, and `$.time.created`. These match opencode's current schema but could change in a future version.

## Disclaimer

This project was entirely **vibe-coded** using the very tool it analyzes (opencode). It is **untested and unverified**. The `cache_read` field in opencode's telemetry does not map cleanly to DeepSeek's `prompt_cache_hit_tokens` billing metric, so the cache-hit rate is a configurable assumption, not a calculation. Use the output as a rough estimate, not an invoice.
