# AGENTS.md — AI Agent Guide for X OTC Top List Bot

This file is for **Cursor, Copilot, Claude, and other coding agents** working in this repository. Read this before making changes.

## Project summary

**X OTC Top List Bot** posts scheduled OTC top-5 rankings to X as `@play_wallst`. It:

1. Bootstraps local workspace on first run (`bootstrap.py`)
2. Downloads OTC Markets screener CSV data (`data_grabber.py`)
3. Ranks top 5 penny stocks in two price tiers (low / high)
4. Posts **3-tweet threads** (low → high → follow CTA) via `main.py` + `x_api.py`
5. Stores daily history in SQLite (`db.py`) for a weekly recap

Entry point: `main.py`. No web server, no frontend, no test suite yet.

## Critical constraints

### Never commit secrets

Gitignored — never stage:

- `_DATA/.env`, `_DATA/x_oauth2_token.json`, `_DATA/*.db`
- `_logs/*`, `_DATA/Stock_Screener.csv`

Use `_DATA/.env.example` for documentation. Update it when adding env vars.

### Do not break first-run bootstrap

| Function | When | Behavior |
|----------|------|----------|
| `ensure_workspace()` | `setup_x_oauth.py` | Dirs + `.env` template; no credential check |
| `bootstrap(strict=True)` | `main.py` | Exits with instructions if OAuth 1.0 incomplete |
| `write_oauth1_tokens()` | `setup_x_oauth.py` | Writes user tokens to `_DATA/.env` |

Required OAuth 1.0 keys: `Consumer_Key`, `Secret_Key`, `OAuth1_Access_Token`, `Access_Token_Secret`.

### Do not break posting idempotency

`_logs/tweet_log.json` keys per trading day:

| Key | Meaning |
|-----|---------|
| `Morning_low` / `Morning_high` / `Morning_follow` | Tier + CTA posted |
| `Morning_root_id` / `Morning_last_id` | Thread IDs for reply chaining |
| `Morning` | Full morning update complete |
| Same pattern for `Evening_*` | |
| `weekly` | Weekly recap posted |

`run_update()` in `main.py` loads the log once, mutates `today_log` in memory, saves via `_persist_tweet_log()` after each successful post.

### X API posting

- Library: **`xdk`** (not tweepy)
- Wrapper: `x_api.post_post(text, reply_to_id=None)` → post ID or `None`
- OAuth 1.0a is the reliable path; see [docs/X_API_AUTHENTICATION.md](docs/X_API_AUTHENTICATION.md)

### Tweet limits

- Max **280 characters** — `tweets.generate_tweet()` returns `None` if over
- Skip zero/NaN volume (no `VOL 0K`)
- Hashtags: `#OTC #pennystock #PlayingWallStreet`
- Follow CTA: `tweets.FOLLOW_TWEET`

## File map

| Task | File(s) |
|------|---------|
| Paths, schedule, tier constants | `config.py` |
| First-run setup | `bootstrap.py` |
| Scheduler, `run_update`, `run_weekly_update` | `main.py` |
| OTC download, filters, ranking | `data_grabber.py` |
| Tweet formatting | `tweets.py` |
| Tweet dedup log | `tweet_log.py` |
| SQLite history | `db.py` |
| NYSE calendar | `market_calendar.py` |
| X SDK, OAuth, posting | `x_api.py` |
| Logging | `logger.py` |
| OAuth setup | `setup_x_oauth.py`, `setup_x_oauth2.py` |
| Auth diagnostics | `test_oauth2.py` |

## Architecture

```
main.py
  bootstrap() → config.ENV_PATH
  run_update() → data_grabber → tweets → x_api.post_post (×3 thread)
  run_weekly_update() → db.get_weekly_top5() → tweets.generate_weekly_tweet()
  scheduled_job() → market_calendar.is_market_day()
```

## Coding conventions

- Minimize scope; match existing style
- Imports at top of file
- Logging via `logger.info/error/warning/debug`
- Timezone: `config.LOCAL_TZ` (America/New_York)
- Market days: `market_calendar.is_market_day()` (NYSE calendar)
- No commits unless the user explicitly asks

## Verification

```bash
python -m py_compile config.py market_calendar.py tweets.py tweet_log.py db.py bootstrap.py main.py x_api.py data_grabber.py logger.py
python data_grabber.py
python test_oauth2.py
python main.py
```

## Documentation index

| Document | Audience |
|----------|----------|
| [README.md](README.md) | Users |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Operators |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Developers |
| [docs/X_API_AUTHENTICATION.md](docs/X_API_AUTHENTICATION.md) | X API setup |
| [SECURITY.md](SECURITY.md) | Secret handling |
| **AGENTS.md** (this file) | AI agents |

## CLI (Phase 3)

Entry point: `python cli.py` (or `python main.py`).

| Flag | Behavior |
|------|----------|
| `--preview` | Print tweets; `ensure_workspace()` only (no OAuth gate) |
| `--dry-run` | No `post_post`, no tweet log/DB writes; fake post IDs |
| `--once Morning\|Evening\|weekly` | Single update then exit |
| `--force` | Ignore tweet-log dedup for `--once` |
| `--skip-auth-check` | Skip X verify on scheduler start |

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
```

## Known gaps

- `pip install` not automated by bootstrap
- OAuth 2.0 tokens in `.env` may be expired

## GitHub checklist

1. `git status` — no `.env`, `.db`, `_logs` staged
2. Update docs if behavior changes
3. Update `_DATA/.env.example` for new env vars
4. User must request commits explicitly
