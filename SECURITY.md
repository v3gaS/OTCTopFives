# Security Policy

## Reporting a vulnerability

If you discover a security issue in this repository, **do not open a public issue** with exploit details. Contact the repository owner privately.

## Secrets and sensitive data

This project handles **X (Twitter) API credentials** and posts to a live account. Treat all credentials as compromised if they ever appear in git history, logs, or screenshots.

### Never commit

| Path | Why |
|------|-----|
| `_DATA/.env` | API keys, OAuth tokens |
| `_DATA/x_oauth2_token.json` | OAuth 2.0 token cache |
| `_DATA/keys.py` | Legacy env loader (local only) |
| `_DATA/*.db` | Historical market data |
| `_DATA/Stock_Screener.csv` | Downloaded OTC CSV cache |
| `_logs/*` | May contain tweet text and API errors |

### Safe to commit

| Path | Purpose |
|------|---------|
| `_DATA/.env.example` | Empty credential template |
| `_DATA/.gitkeep` | Preserves directory on clone |
| `_logs/.gitkeep` | Preserves directory on clone |

### Local setup (first run)

Bootstrap creates `_DATA/.env` from the example template if missing and sets `chmod 600` where the OS supports it:

```bash
python main.py   # creates .env from .env.example if needed, then exits until creds are filled
```

Or manually:

```bash
cp _DATA/.env.example _DATA/.env
chmod 600 _DATA/.env
```

`python setup_x_oauth.py` writes `OAuth1_Access_Token` and `Access_Token_Secret` into `_DATA/.env` via `python-dotenv` — do not log or commit the file afterward.

### If secrets were committed

1. **Revoke and regenerate** all X API keys/tokens in the [X Developer Portal](https://developer.x.com/) immediately.
2. Remove files from the git index:
   ```bash
   git rm --cached _DATA/.env _DATA/keys.py _DATA/*.db _logs/*
   ```
3. If secrets were pushed to GitHub, consider [removing them from git history](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) and rotating credentials again after the purge.

### Safe defaults in this repo

- `.gitignore` blocks secrets, databases, logs, and CSV downloads.
- `_DATA/.env.example` contains **placeholder keys only** — no real values.
- CI (`.github/workflows/ci.yml`) fails if forbidden paths are tracked.
- Documentation references env var **names**, not values.

## Runtime security

- Run the bot on a trusted machine with filesystem permissions restricting `_DATA/.env` (e.g. `chmod 600 _DATA/.env`).
- Do not expose setup scripts (`setup_x_oauth.py`, `setup_x_oauth2.py`) on a public network without additional auth.
- OAuth 2.0 callback listens on `127.0.0.1` by default — keep it localhost-only.
- Bootstrap prints setup instructions to stdout — safe for local use; avoid capturing output in shared logs with sensitive paths.

## Dependencies

Review `requirements.txt` before installing in production. Pin versions if you deploy long-term.

## Related docs

- [docs/OPERATIONS.md](docs/OPERATIONS.md) — deployment and credential setup
- [docs/X_API_AUTHENTICATION.md](docs/X_API_AUTHENTICATION.md) — X API credential types
- [AGENTS.md](AGENTS.md) — agent rules for secret handling
