<p align="center">
  <img src="assets/banner.svg" alt="X OTC Top List Bot — automated OTC top lists for @play_wallst on X" width="820"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/X%20API-official%20SDK-black?logo=x" alt="X API"/>
  <img src="https://img.shields.io/badge/schedule-NYSE%20calendar-22c55e" alt="NYSE schedule"/>
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License"/>
</p>

<p align="center">
  <strong>X OTC Top List Bot</strong> · posts as <a href="https://x.com/play_wallst">@play_wallst</a>
</p>

# X OTC Top List Bot

Automated bot that downloads [OTC Markets](https://www.otcmarkets.com/) screener data and posts **top-5 penny stock rankings** to X on a US market-day schedule.

**Credit:** [@play_wallst](https://x.com/play_wallst)

Each morning and evening update is a **3-tweet thread**: low price tier → high price tier → follow CTA.

## Features

- **First-run bootstrap** — creates folders, `.env` template, and database; guides you through keys
- **Scheduled posts** — 10:30 AM OPEN and 4:00 PM CLOSE (US/Eastern), NYSE calendar aware
- **Two price tiers** — $0.0025–$0.10 and $0.10–$1.00, ranked by volume + momentum
- **Threaded replies** — high tier and follow tweet chain off the previous post
- **No duplicate symbols** — low-tier picks are excluded from the high tier
- **Weekly recap** — top 5 by total volume over the past 7 trading days
- **Crash-safe dedup** — per-tier tweet log prevents double-posting after restarts
- **Official X SDK** — [`xdk`](https://docs.x.com/xdks/python/overview) with OAuth 1.0a posting

## Quick start

```bash
git clone <your-repo-url>
cd OTCTopFives
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**1. Add app keys** — edit `_DATA/.env` (created automatically on first run if missing):

```env
Consumer_Key=your_consumer_key
Secret_Key=your_consumer_secret
```

**2. Generate posting tokens** (one-time browser step):

```bash
python setup_x_oauth.py
```

Opens X → authorize → enter PIN → tokens saved to `_DATA/.env` automatically.

**3. Verify and run:**

```bash
python test_oauth2.py    # confirm posting access
python main.py           # start bot (Ctrl+C to stop)
```

On first `python main.py`, the bot creates `_DATA/`, `_logs/`, copies `.env.example` → `.env` if needed, initializes the database, and **exits with instructions** if credentials are not ready yet.

See **[docs/OPERATIONS.md](docs/OPERATIONS.md)** for the full setup and deployment guide.

## First-run checklist

| Step | Who does it | Automatic? |
|------|-------------|------------|
| `pip install -r requirements.txt` | You | No |
| Create `_DATA/` and `_logs/` | Bot (`bootstrap.py`) | Yes |
| Copy `_DATA/.env.example` → `.env` | Bot | Yes |
| Create SQLite database | Bot (`setup_db()`) | Yes |
| Enter `Consumer_Key` + `Secret_Key` | You | No |
| OAuth 1.0 user tokens | You via `setup_x_oauth.py` | Semi-auto (browser + PIN) |
| Start scheduler | Bot after creds OK | Yes |

**Alternative:** paste all four OAuth 1.0 values from the [X Developer Portal](https://developer.x.com/) into `_DATA/.env` and skip `setup_x_oauth.py`.

## Schedule (US/Eastern)

| Time | Posts |
|------|-------|
| **10:30 AM** | Morning OPEN — 3-tweet thread (low → high → follow) |
| **4:00 PM** | Evening CLOSE — 3-tweet thread |
| **Last trading day of week** | Weekly recap (standalone tweet) |

Runs only on **NYSE market days** (holidays skipped). Polls every 60 seconds.

## Example thread

**Tweet 1 — Low tier**
```
📊 Top 5 OTC stocks on OPEN (.0025 to .10) · May 25

$AABB - $0.0155 (+0.03%) - VOL 13.3M
$HYSR - $0.0264 (+0.04%) - VOL 12.2M
...

#OTC #pennystock #PlayingWallStreet
```

**Tweet 2 — High tier** (reply)

**Tweet 3 — Follow CTA** (reply)
```
📣 If these OTC top 5 posts help you, please follow.

It costs real money to bring this data to X every day — your follow helps keep these updates coming. Thank you! 🙏
```

## Stock selection

| Tier | Price | Min volume | Change |
|------|-------|------------|--------|
| Low | $0.0025 – $0.10 | 1M | > 0% |
| High | $0.10 – $1.00 | 100K | > 0% |

Ranked by: **70% volume + 30% % change**. Zero/NaN volumes are skipped (no `VOL 0K`).

## Configuration

Minimum for posting (OAuth 1.0a — recommended):

```env
Consumer_Key=
Secret_Key=
OAuth1_Access_Token=
Access_Token_Secret=
```

Full auth guide: **[docs/X_API_AUTHENTICATION.md](docs/X_API_AUTHENTICATION.md)**

```bash
python setup_x_oauth.py      # OAuth 1.0a — recommended; writes tokens to .env
python setup_x_oauth2.py     # OAuth 2.0 PKCE (optional)
python test_oauth2.py        # diagnose credentials
```

## CLI

```bash
python cli.py                    # run scheduler (same as python main.py)
python cli.py --preview          # download data and print tweet previews (no X creds)
python cli.py --dry-run --once Morning   # build morning thread without posting
python cli.py --once Evening     # post evening update once and exit
python cli.py --once weekly      # post weekly recap once and exit
python cli.py --once Morning --force     # ignore tweet-log dedup for that run
```

## Utilities

| Command | Purpose |
|---------|---------|
| `python cli.py` | Run the scheduled bot |
| `python cli.py --preview` | Preview tweets without posting |
| `python setup_x_oauth.py` | One-time OAuth 1.0a token flow → saves to `.env` |
| `python test_oauth2.py` | Diagnose X API credentials |
| `python data_grabber.py` | Test OTC Markets CSV download |
| `pytest tests/` | Run automated tests (`pip install -r requirements-dev.txt`) |

## Project layout

```
cli.py                  Command-line entry (--dry-run, --once, --preview)
main.py                 Scheduler and orchestration
runtime.py              CLI runtime flags (dry-run, force)
config.py               Paths, schedule, tier constants
tests/                  Automated pytest suite
deploy/                 launchd plist template for macOS
bootstrap.py            First-run dirs, .env template, credential gate
data_grabber.py         OTC CSV download + ranking
tweets.py               Tweet formatting and follow CTA
tweet_log.py            Post deduplication log
db.py                   SQLite daily history
market_calendar.py      NYSE trading-day helpers
x_api.py                Official X SDK client
logger.py               Rotating logs
setup_x_oauth*.py       Credential setup helpers
test_oauth2.py          Auth diagnostics

_DATA/
  .env.example          Template (committed)
  .env                  Your secrets (NEVER commit — auto-created on first run)
  otc_data.db           Weekly history (local, gitignored)

_logs/
  tweet_log.json        Post deduplication (gitignored)
  otc_bot.log           Application log (gitignored)

docs/
  ARCHITECTURE.md       System design
  OPERATIONS.md         Runbook & troubleshooting
  X_API_AUTHENTICATION.md  X API reference
  ANIMATED_README.md    Animated GitHub banner docs

assets/
  banner.svg            Animated README banner

AGENTS.md               Guide for AI coding agents
SECURITY.md             Secret handling policy
CONTRIBUTING.md         Contribution guidelines
```

## Documentation

| Doc | For |
|-----|-----|
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Setup, deploy, troubleshoot |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Data flow, tweet log, DB schema |
| [docs/X_API_AUTHENTICATION.md](docs/X_API_AUTHENTICATION.md) | X API credentials for any bot |
| [docs/ANIMATED_README.md](docs/ANIMATED_README.md) | Animated banner for GitHub |
| [AGENTS.md](AGENTS.md) | AI agent conventions |
| [SECURITY.md](SECURITY.md) | Never commit secrets |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Pull request guidelines |

## Security

**Never commit** `_DATA/.env`, databases, or logs. This repo ships `.env.example` with empty placeholders only.

If credentials were ever pushed to GitHub, revoke them in the [X Developer Portal](https://developer.x.com/) immediately. See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)

## Animated banner

The README banner is an animated SVG with a scrolling ticker and chart. Edit [`assets/banner.svg`](assets/banner.svg) or read [docs/ANIMATED_README.md](docs/ANIMATED_README.md).

---

<p align="center">
  <sub>Created for <a href="https://x.com/play_wallst"><strong>@play_wallst</strong></a> · X OTC Top List Bot</sub>
</p>
