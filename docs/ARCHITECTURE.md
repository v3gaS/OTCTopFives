# Architecture

X OTC Top List Bot is a long-running Python asyncio bot that downloads OTC Markets screener data, ranks penny stocks into two price tiers, and posts threaded updates to X on an NYSE trading-day schedule.

## High-level flow

```mermaid
flowchart LR
    subgraph startup [Startup]
        S0[bootstrap]
        S1[setup_db]
        S2[prune_tweet_log]
        S0 --> S1 --> S2
    end

    subgraph scheduler [main.py]
        A[scheduled_job every 60s]
        A --> B{NYSE market day?}
        B -->|no| Z[skip]
        B -->|yes| C{time >= 10:30?}
        C --> D[run_update Morning]
        C --> E{time >= 16:00?}
        E --> F[run_update Evening]
        E --> G{last trading day?}
        G --> H[run_weekly_update]
    end

    subgraph data [data_grabber.py]
        I[download_data CSV]
        J[process_data filter + rank]
    end

    subgraph post [x_api.py]
        K[post_post]
        L[X API posts.create]
    end

    S2 --> A
    D --> I --> J --> K --> L
    F --> I
    H --> M[(otc_data.db)]
    J --> M
```

## Module responsibilities

| Module | Role |
|--------|------|
| `config.py` | Paths, schedule times, tier thresholds, ranking weights |
| `cli.py` | CLI entry (`--dry-run`, `--once`, `--preview`, `--force`) |
| `runtime.py` | Runtime flags set by CLI |
| `bootstrap.py` | First-run dirs, `.env` template, OAuth 1.0 credential gate |
| `main.py` | Scheduler, `run_update`, `run_weekly_update` orchestration |
| `tests/` | Pytest suite (no network; uses fixtures) |
| `tweets.py` | Tweet formatting, volume display, follow CTA, weekly tweet |
| `tweet_log.py` | Load/save/prune post deduplication log |
| `db.py` | SQLite `daily_top5` table and weekly aggregation |
| `market_calendar.py` | NYSE `is_market_day`, `is_last_trading_day_of_week` |
| `data_grabber.py` | OTC Markets CSV download, tier filters, top-5 ranking |
| `x_api.py` | Official `xdk` client, OAuth 1.0/2.0, `posts.create` |
| `logger.py` | Rotating file + console logging |
| `setup_x_oauth.py` | OAuth 1.0a browser flow; writes tokens to `.env` |
| `setup_x_oauth2.py` | OAuth 2.0 PKCE browser flow |
| `test_oauth2.py` | Credential diagnostics |

## First-run bootstrap

See [OPERATIONS.md](OPERATIONS.md). `bootstrap(strict=True)` in `main.py` creates dirs, copies `.env.example`, and exits until OAuth 1.0 is configured.

## Stock selection

Data source: [OTC Markets stock screener CSV](https://www.otcmarkets.com/research/stock-screener/api/downloadCSV).

Constants in `config.py`:

| Tier | Price | Min volume | Change |
|------|-------|------------|--------|
| Low | $0.0025 – $0.10 | 1,000,000 | > 0% |
| High | $0.10 – $1.00 | 100,000 | > 0% |

Score: `0.7 × Vol_norm + 0.3 × Change_norm`. Low-tier symbols excluded from high tier.

## Thread posting model

Each Morning/Evening update: up to **3 chained replies** (low → high → follow CTA).

State in `_logs/tweet_log.json`. `run_update()` caches tier tweets once, loads log once per update, saves after each successful post.

## Database

SQLite at `_DATA/otc_data.db` — table `daily_top5`. Written only after a complete Morning/Evening update.

## Schedule (America/New_York)

| Trigger | Condition |
|---------|-----------|
| Morning | `time >= 10:30` and `Morning` not logged |
| Evening | `time >= 16:00` and `Evening` not logged |
| Weekly | Last NYSE trading day of week, `weekly` not logged |

## Authentication

OAuth 1.0a recommended. See [X_API_AUTHENTICATION.md](X_API_AUTHENTICATION.md).

## Dependencies

```
pandas, pytz, pandas-market-calendars, python-dotenv, xdk, requests
```

## Local-only files

See [SECURITY.md](../SECURITY.md).
