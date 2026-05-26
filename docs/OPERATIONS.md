# Operations Runbook

Guide for running X OTC Top List Bot in development and production.

## First-time setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd OTCTopFives
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

This is the **only manual install step** — bootstrap does not run `pip install`.

### 2. Configure credentials

#### What happens automatically

When you run `python main.py` for the first time, `bootstrap.py`:

| Action | Automatic |
|--------|-----------|
| Create `_DATA/` and `_logs/` | Yes |
| Copy `_DATA/.env.example` → `_DATA/.env` if missing | Yes |
| Set `.env` permissions to `600` (where supported) | Yes |
| Create SQLite database (`setup_db()`) | Yes (after creds OK) |
| Exit with setup instructions if creds missing | Yes |

#### What you do manually

**Step A — App keys**

Edit `_DATA/.env` and add your OAuth 1.0 **app** credentials from [developer.x.com](https://developer.x.com/) → your app → Keys and Tokens:

```env
Consumer_Key=your_consumer_key
Secret_Key=your_consumer_secret
```

**Step B — User posting tokens** (pick one)

| Method | Command | Notes |
|--------|---------|-------|
| **Recommended** | `python setup_x_oauth.py` | Browser auth → enter PIN → tokens saved to `.env` |
| Portal paste | Edit `.env` directly | Paste all four OAuth 1.0 values from portal |

```bash
python setup_x_oauth.py
```

**Step C — Verify**

```bash
python test_oauth2.py
```

Expect: `OAuth1 configured: True` and posting verification success.

Full auth details: [X_API_AUTHENTICATION.md](X_API_AUTHENTICATION.md).

### 3. Test data download

```bash
python data_grabber.py
```

Should print low/high tier DataFrames without errors. Confirms no symbol overlap between tiers.

### 4. Run the bot

```bash
python cli.py
```

Or `python main.py` (equivalent).

**Useful CLI flags:**

| Flag | Purpose |
|------|---------|
| `--preview` | Download OTC data and print tweets; no X credentials required |
| `--dry-run` | Log what would be posted; no X posts, tweet log, or DB writes |
| `--once Morning` / `Evening` / `weekly` | Run one update and exit |
| `--force` | With `--once`, ignore tweet-log dedup for that run |
| `--skip-auth-check` | Skip X API verification on scheduler startup |

Examples:

```bash
python cli.py --preview
python cli.py --dry-run --once Morning
python cli.py --once Evening
```

Startup order:

1. Bootstrap + credential check
2. Database init + tweet log prune
3. Auth verification (warnings only if read fails)
4. `scheduled_job()` immediately, then every 60 seconds

Press `Ctrl+C` to stop.

## Setup flow diagram

```
pip install -r requirements.txt
         ↓
Edit _DATA/.env  →  Consumer_Key + Secret_Key
         ↓
python setup_x_oauth.py  →  browser + PIN  →  tokens saved to .env
         ↓
python test_oauth2.py  →  verify posting
         ↓
python main.py  →  scheduler runs
```

## What happens each trading day

| Time (ET) | Action |
|-----------|--------|
| 10:30+ | Morning thread: low tier → high tier → follow CTA |
| 16:00+ | Evening thread: same structure with CLOSE headers |
| Last market day of week, 16:00+ | Weekly recap tweet (standalone) |

Non-trading days: bot idle, no posts.

### Thread structure

Each Morning/Evening update posts up to **3 replies in one thread**:

1. **Low tier** — $0.0025–$0.10 top 5
2. **High tier** — $0.10–$1.00 top 5 (reply)
3. **Follow CTA** — ask for follow / mention posting cost (reply)

If only one tier has qualifying stocks, the follow CTA still replies to that tier's tweet.

## Logs and state

| Path | Contents | Created by |
|------|----------|------------|
| `_DATA/.env` | X API credentials | Bootstrap or you |
| `_DATA/otc_data.db` | Daily top-5 history | `setup_db()` on first run |
| `_logs/tweet_log.json` | Per-day post deduplication | First post or prune |
| `_logs/otc_bot.log` | Rotating debug log | First log write |

Tweet log is pruned on startup: entries older than 90 days or on non-trading days are removed.

## Troubleshooting

### Bot exits immediately with "first-time setup"

OAuth 1.0 credentials are incomplete. Follow the printed instructions:

- Missing app keys → add `Consumer_Key` and `Secret_Key` to `_DATA/.env`
- Have app keys but no user tokens → run `python setup_x_oauth.py`

### Posts fail with 401/403

- Regenerate OAuth 1.0 tokens in the X Developer Portal or re-run `setup_x_oauth.py`
- Confirm app has **Read and Write** (not Read only)
- Run `python test_oauth2.py` and read the error section
- See [X_API_AUTHENTICATION.md](X_API_AUTHENTICATION.md)

### Duplicate tweets after crash

The tweet log tracks each part separately (`Morning_low`, `Morning_high`, `Morning_follow`). Restarting the bot should resume without reposting completed parts. Inspect `_logs/tweet_log.json` for today's date if duplicates occur.

### No stocks qualify

Filters require positive change and minimum volume. On quiet days one or both tiers may be empty — that tier is skipped. Follow CTA still posts if at least one tier succeeded.

### `VOL 0K` in tweets

Zero/NaN volumes are skipped in current code. If you see `0K`, pull latest `main.py`.

### OTC download fails

- Check network connectivity to `otcmarkets.com`
- Review `_logs/otc_bot.log` for HTTP errors (429, timeout)
- `data_grabber.py` retries up to 5 times with backoff

### Weekly recap empty

Requires at least one **complete** Morning or Evening update in the past 7 days that wrote to `otc_data.db`.

## Production deployment (macOS launchd)

A template plist is in [`deploy/com.playwallst.xotctoplist.plist`](../deploy/com.playwallst.xotctoplist.plist). Copy it to `~/Library/LaunchAgents/`, replace `/ABSOLUTE/PATH/TO/OTCTopFives` with your install path, then:

```bash
launchctl load ~/Library/LaunchAgents/com.playwallst.xotctoplist.plist
```

Manual example (same structure):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.playwallst.otctopfives</string>
  <key>ProgramArguments</key>
  <array>
    <string>/path/to/OTCTopFives/.venv/bin/python</string>
    <string>/path/to/OTCTopFives/cli.py</string>
  </array>
  <key>WorkingDirectory</key>
  <string>/path/to/OTCTopFives</string>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/path/to/OTCTopFives/_logs/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>/path/to/OTCTopFives/_logs/launchd.err.log</string>
</dict>
</plist>
```

Load:

```bash
launchctl load ~/Library/LaunchAgents/com.playwallst.otctopfives.plist
```

Prerequisites on the deployment machine:

1. `pip install -r requirements.txt` in the venv
2. `_DATA/.env` with all four OAuth 1.0 values (copy securely — do not commit)
3. Run `python test_oauth2.py` once before enabling KeepAlive

## Safe git workflow

Before pushing to GitHub:

```bash
git status
```

Confirm `_DATA/.env`, `*.db`, and `_logs/*` are **not** staged. If they appear:

```bash
git rm --cached _DATA/.env _DATA/keys.py _DATA/*.db _logs/*
```

See [SECURITY.md](../SECURITY.md) if secrets were ever committed.

## Useful commands

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
python cli.py --preview
python cli.py --dry-run --once Morning
python setup_x_oauth.py                                # OAuth 1.0 token flow
python test_oauth2.py                                    # auth diagnostics
python data_grabber.py                                   # live CSV test
python cli.py                                            # run scheduler
```

## Related docs

| Doc | Purpose |
|-----|---------|
| [README.md](../README.md) | Overview and quick start |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System design |
| [X_API_AUTHENTICATION.md](X_API_AUTHENTICATION.md) | Credential setup |
| [AGENTS.md](../AGENTS.md) | AI agent conventions |
| [SECURITY.md](../SECURITY.md) | Secret handling |
