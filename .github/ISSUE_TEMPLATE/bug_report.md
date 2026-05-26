---
name: Bug report
about: Report a problem with the bot
title: "[bug] "
labels: bug
assignees: ''
---

**Describe the bug**
A clear description of what went wrong.

**When did it happen?**
Date/time (US/Eastern if schedule-related), which update (Morning / Evening / Weekly / first-run setup).

**Logs**
Paste relevant lines from `_logs/otc_bot.log` or terminal output — **redact any tokens or secrets**.

**Environment**
- OS:
- Python version:
- Auth method (OAuth 1.0 / OAuth 2.0):
- First run or existing install?

**Setup checklist** (if startup/auth related)
- [ ] `pip install -r requirements.txt` completed
- [ ] `_DATA/.env` exists with `Consumer_Key` + `Secret_Key`
- [ ] `OAuth1_Access_Token` + `Access_Token_Secret` set (via `setup_x_oauth.py` or portal)
- [ ] `python test_oauth2.py` posting check passes

**Additional context**
Screenshots or tweet links if helpful.
