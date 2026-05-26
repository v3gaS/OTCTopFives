# X API Authentication Guide

Reference for integrating the [X Developer Platform](https://docs.x.com/overview) into automated apps (bots, schedulers, scripts).

This document captures lessons from the OTCTopFives bot migration from legacy Tweepy to the official [Python XDK](https://docs.x.com/xdks/python/overview.md) and pay-per-use API.

**Related project docs:** [README](../README.md) · [Operations](OPERATIONS.md) · [Architecture](ARCHITECTURE.md) · [AGENTS](../AGENTS.md) · [Security](../SECURITY.md)

---

## Three different credentials (do not mix them up)

X provides **three separate tokens**. All can appear under "Keys and Tokens" in the Developer Console, but they are **not interchangeable**.

| Portal section | `.env` variable | Auth type | Use for | Post as user? |
|----------------|---------------|-----------|---------|---------------|
| **App-Only Authentication → Bearer Token** | `Bearer_Token` | App-only (OAuth 2.0 client credentials) | Read public data: search, lookup, streams | No |
| **OAuth 1.0 Keys → Access Token and Secret** | `OAuth1_Access_Token`, `Access_Token_Secret` | OAuth 1.0a user context | Post, delete, user-context writes | Yes |
| **OAuth 2.0 Keys → Access Token** | `OAuth2_Access_Token`, `Refresh_Token` | OAuth 2.0 user context (PKCE) | Post, delete, user-context writes | Yes |

### Critical distinction

Both app-only and OAuth 2.0 user tokens are sent as:

```http
Authorization: Bearer <token>
```

They look similar in HTTP headers but authenticate **different contexts**:

- **`Bearer_Token`** → your **app** (read-only for most endpoints)
- **`OAuth2_Access_Token`** → a **user** who authorized your app (required for posting)

Putting the app `Bearer_Token` in `OAuth2_Access_Token` will always fail for posting.

Official reference: [Authentication overview](https://docs.x.com/fundamentals/authentication/overview.md)

---

## Recommended `.env` layout

Use **distinct variable names** for each credential. Never reuse `Access_Token` for both OAuth 1.0 and OAuth 2.0 — dotenv loaders keep only one value when keys duplicate.

```env
###################################
#     X API Key - X Developer     #
###################################

# App-Only Authentication (read/search)
Bearer_Token=

# OAuth 1.0 Credentials (long-lived posting — simplest for bots)
Consumer_Key=
Secret_Key=
OAuth1_Access_Token=
Access_Token_Secret=

# OAuth 2.0 Credentials (PKCE user context — short-lived access token)
Client_ID=
Client_Secret=
OAuth2_Access_Token=
Refresh_Token=

# Optional
Redirect_URI=http://127.0.0.1:8080/callback
X_AUTH_METHOD=auto
```

Store `.env` outside version control. Never commit secrets.

On first run, `python main.py` copies `_DATA/.env.example` → `_DATA/.env` automatically if the file is missing. See [Operations — First-time setup](OPERATIONS.md#first-time-setup).

---

## Which auth method to choose

| Method | Best for | Token lifetime | Setup effort |
|--------|----------|----------------|--------------|
| **OAuth 1.0a** | Scheduled bots, server scripts | Long-lived until revoked | Low — click Generate in portal |
| **OAuth 2.0 PKCE** | Web apps, fine-grained scopes | ~2 hours (refresh with `offline.access`) | Medium — browser OAuth flow |
| **Bearer Token only** | Read-only dashboards, search | Until revoked | Already in portal |

For unattended bots that only post on a schedule, **OAuth 1.0a is usually the best choice**.

Official posting guide: [Manage Posts quickstart](https://docs.x.com/x-api/posts/manage-tweets/quickstart.md)

---

## OAuth 1.0a setup (recommended for bots)

### Portal steps

1. Open [X Developer Console](https://developer.x.com/) → your app → **Keys and Tokens**
2. Under **OAuth 1.0 Keys**, copy **Consumer Key** and **Consumer Secret**
3. Under **Access Token and Secret** for your account, click **Generate**
4. Copy both values immediately (secret is shown once)

### `.env` mapping

| Portal label | `.env` key |
|--------------|------------|
| Consumer Key | `Consumer_Key` |
| Consumer Secret | `Secret_Key` |
| Access Token | `OAuth1_Access_Token` |
| Access Token Secret | `Access_Token_Secret` |

### Python XDK usage

```python
from xdk import Client
from xdk.oauth1_auth import OAuth1

oauth1 = OAuth1(
    api_key=consumer_key,
    api_secret=consumer_secret,
    callback="oob",
    access_token=oauth1_access_token,
    access_token_secret=access_token_secret,
)
client = Client(auth=oauth1)

response = client.posts.create({"text": "Hello from the X API!"})
```

Notes:

- `callback="oob"` is required by the XDK even when using pre-generated tokens
- OAuth 1.0 uses `Consumer_Key` / `Secret_Key`, **not** `Client_ID` / `Client_Secret`

### One-time CLI helper (this repo)

**Option A — Interactive flow (recommended)**

1. Add `Consumer_Key` and `Secret_Key` to `_DATA/.env`
2. Run:

```bash
python setup_x_oauth.py
```

This opens X in your browser, prompts for the authorization PIN, and **writes** `OAuth1_Access_Token` and `Access_Token_Secret` directly into `_DATA/.env` (via `bootstrap.write_oauth1_tokens()`).

**Option B — Portal generate**

Generate Access Token + Secret in the Developer Portal and paste all four values into `_DATA/.env` manually.

Verify:

```bash
python test_oauth2.py
python main.py
```

---

## OAuth 2.0 setup (PKCE user context)

OAuth 2.0 user tokens **cannot** be invented or permanently copied from the portal like OAuth 1.0. Per [official docs](https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code.md):

- Supported grant types: **Authorization Code + PKCE** and **Refresh Token** only
- Default access token lifetime: **~2 hours**
- Use scope **`offline.access`** to receive a `Refresh_Token`
- Posting requires scopes: **`tweet.write`**, **`users.read`**, **`tweet.read`**

### Portal prerequisites

1. **User authentication settings** → enable OAuth 2.0
2. Register an exact-match callback URL, e.g. `http://127.0.0.1:8080/callback`
3. App type: **Automated App / Bot** or **Web App** (confidential client → you get `Client_Secret`)
4. Copy **Client ID** and **Client Secret** (separate from OAuth 1.0 Consumer Key/Secret)

### One-time CLI helper (this repo)

```bash
python setup_x_oauth2.py
```

This runs the PKCE browser flow and saves tokens to:

```
_DATA/x_oauth2_token.json
```

Optionally copy the printed `OAuth2_Access_Token` and `Refresh_Token` into `.env` as backup.

### Python XDK usage (correct pattern)

OAuth 2.0 user tokens must use **`access_token=`** (user context). Do **not** pass them to `bearer_token=` — that parameter is for the app-only Bearer Token.

```python
from xdk import Client

client = Client(
    access_token=oauth2_user_access_token,
    token=token_dict,           # includes refresh_token, expires_at
    client_id=client_id,
    client_secret=client_secret,
    redirect_uri=redirect_uri,
    scope=["tweet.read", "tweet.write", "users.read", "offline.access"],
)

response = client.posts.create({"text": "Hello from OAuth 2.0!"})
```

Official SDK auth docs: [Python XDK authentication](https://docs.x.com/xdks/python/authentication.md)

### Refresh flow (confidential clients)

For apps with `Client_Secret`, refresh uses HTTP Basic auth against:

```
POST https://api.x.com/2/oauth2/token
grant_type=refresh_token
refresh_token=<Refresh_Token>
```

This repo refreshes automatically and updates `_DATA/x_oauth2_token.json`.

---

## Auth selection in this repo

`x_api.py` supports an optional env flag:

```env
X_AUTH_METHOD=auto    # default: OAuth 1.0 first, then OAuth 2.0
X_AUTH_METHOD=oauth1  # force OAuth 1.0a
X_AUTH_METHOD=oauth2  # force OAuth 2.0 PKCE
```

Read-only operations always use `Bearer_Token` (app-only).

---

## SDK gotchas (Python XDK)

| Issue | Wrong | Correct |
|-------|-------|---------|
| Posting with OAuth 2.0 | `Client(bearer_token=oauth2_access_token)` | `Client(access_token=oauth2_access_token, token=...)` |
| Posting API call | `client.posts.create(text="...")` | `client.posts.create({"text": "..."})` |
| OAuth 1.0 init | omitting `callback` | `callback="oob"` |
| Duplicate `.env` keys | two lines named `Access_Token` | `OAuth1_Access_Token` and `OAuth2_Access_Token` |
| Posting with app bearer | `Bearer_Token` on `POST /2/tweets` | user token via OAuth 1.0 or OAuth 2.0 |

Install:

```bash
pip install xdk
```

---

## Diagnostics

Run before deploying any X-posting app:

```bash
python test_oauth2.py
```

Expected output for a healthy bot using OAuth 1.0:

```
App-only read (Bearer_Token)     → OK
OAuth 2.0 (OAuth2_Access_Token)  → FAIL or OK (optional)
Active posting client (auto)       → OK
```

Individual checks in code:

```python
from x_api import verify_read_access, verify_oauth2_access, verify_posting_access

verify_read_access()       # Bearer_Token
verify_oauth2_access()     # OAuth2 only (isolated test)
verify_posting_access()    # whichever method X_AUTH_METHOD selects
```

---

## Endpoint auth requirements (quick reference)

From the [X API v2 authentication mapping](https://docs.x.com/fundamentals/authentication/guides/v2-authentication-mapping.md):

| Endpoint | App Bearer | OAuth 2.0 User | OAuth 1.0a |
|----------|:----------:|:--------------:|:----------:|
| `GET /2/tweets/search/recent` | Yes | Yes | Yes |
| `GET /2/users/me` | No* | Yes | Yes |
| `POST /2/tweets` (create post) | No | Yes | Yes |

\*App bearer may work for some user lookup endpoints in limited form; user-context is required for posting.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `401 Unauthorized` on OAuth 2.0 | Token expired (~2h) or never obtained via PKCE | Run `python setup_x_oauth2.py` |
| `400 invalid_request` on refresh | Stale or revoked `Refresh_Token` | Re-run PKCE setup |
| `403 Forbidden` with Bearer Token | Using app token for user-only endpoint | Use OAuth 1.0 or OAuth 2.0 user token |
| Posting works in test but not scheduled | Wrong auth priority or expired OAuth 2.0 token | Set `X_AUTH_METHOD=oauth1` or refresh OAuth 2.0 |
| OAuth 2.0 ignored | OAuth 1.0 also configured (`auto` mode) | Expected behavior; use `X_AUTH_METHOD=oauth2` to force |
| Duplicate tweets after partial failure | Tweet log not tracking per-tier posts | See `main.py` keys: `Morning_low`, `Morning_high`, `Morning_follow`, etc. |
| Bot exits on startup with setup message | OAuth 1.0 credentials incomplete | Add app keys to `.env`, run `python setup_x_oauth.py` |
| `setup_x_oauth.py` exits immediately | Missing `Consumer_Key` / `Secret_Key` | Add app keys to `_DATA/.env` first |

---

## Official documentation links

- [X Developer Platform overview](https://docs.x.com/overview)
- [Make your first request](https://docs.x.com/x-api/getting-started/make-your-first-request.md)
- [Authentication overview](https://docs.x.com/fundamentals/authentication/overview.md)
- [OAuth 2.0 Authorization Code + PKCE](https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code.md)
- [Manage Posts quickstart](https://docs.x.com/x-api/posts/manage-tweets/quickstart.md)
- [Python XDK authentication](https://docs.x.com/xdks/python/authentication.md)
- [Auth mapping by endpoint](https://docs.x.com/fundamentals/authentication/guides/v2-authentication-mapping.md)
- [Full docs index for LLMs](https://docs.x.com/llms.txt)

---

## Checklist for new apps

- [ ] Create app in [Developer Console](https://developer.x.com/)
- [ ] Copy **Bearer Token** → `Bearer_Token` (reads)
- [ ] Choose posting auth: OAuth 1.0a (bots) or OAuth 2.0 PKCE (web-style)
- [ ] Use **unique `.env` key names** — never duplicate `Access_Token`
- [ ] Set app permissions to **Read and write**
- [ ] For OAuth 2.0: register callback URI, enable `offline.access`, run PKCE setup
- [ ] Install `xdk`, not legacy `tweepy`
- [ ] Run `python test_oauth2.py` before going live
- [ ] Never commit `_DATA/.env` or token JSON files

---

## Files in this repo

| File | Purpose |
|------|---------|
| `x_api.py` | XDK client, credential loading, posting |
| `setup_x_oauth.py` | One-time OAuth 1.0a token generation |
| `setup_x_oauth2.py` | One-time OAuth 2.0 PKCE flow |
| `test_oauth2.py` | Credential diagnostics |
| `_DATA/x_oauth2_token.json` | Cached OAuth 2.0 tokens + refresh metadata |
| `_DATA/.env` | All secrets (gitignored) |
