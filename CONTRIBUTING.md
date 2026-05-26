## Contributing

Thanks for your interest in X OTC Top List Bot.

### Before you start

1. Read [AGENTS.md](AGENTS.md) for architecture and conventions
2. Read [SECURITY.md](SECURITY.md) — never commit `_DATA/.env`, databases, or logs
3. Set up locally:
   ```bash
   pip install -r requirements.txt
   cp _DATA/.env.example _DATA/.env   # or let main.py create it on first run
   # Add Consumer_Key + Secret_Key, then: python setup_x_oauth.py
   ```

### Development workflow

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest tests/ -q
python cli.py --preview     # optional: needs network
python cli.py --dry-run --once Morning
python test_oauth2.py       # optional: needs valid .env
python cli.py               # long-running scheduler
```

### Pull requests

- Keep changes focused and minimal
- Update **all affected docs** if behavior or setup changes:
  - `README.md`
  - `docs/OPERATIONS.md`
  - `docs/ARCHITECTURE.md`
  - `AGENTS.md`
  - `docs/X_API_AUTHENTICATION.md` (if auth changed)
- Update `_DATA/.env.example` if you add new environment variables
- Confirm `git status` shows no secret files staged

### What not to submit

- API keys, tokens, or `.env` files
- `_DATA/*.db`, `_logs/*`, downloaded CSV files
- Unrelated refactors or drive-by formatting

### Documentation map

| File | Update when… |
|------|----------------|
| `README.md` | User-facing behavior or quick start changes |
| `docs/OPERATIONS.md` | Deploy, troubleshoot, or setup flow changes |
| `docs/ARCHITECTURE.md` | Modules, data flow, or tweet log schema changes |
| `AGENTS.md` | Agent constraints or file map changes |
| `docs/X_API_AUTHENTICATION.md` | X API auth patterns change |
