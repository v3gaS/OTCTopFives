## Summary

<!-- What does this PR change and why? -->

## Test plan

- [ ] `pytest tests/ -q`
- [ ] `python cli.py --preview` (if data/tweet logic changed)
- [ ] `python cli.py --dry-run --once Morning` (if posting flow changed)
- [ ] `git status` shows no `_DATA/.env`, `*.db`, or `_logs/*.json` staged
