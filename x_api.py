import json
import os
import time
import warnings
from functools import lru_cache

from dotenv import load_dotenv
from xdk import Client
from xdk.oauth1_auth import OAuth1
from xdk.oauth2_auth import OAuth2PKCEAuth

from config import ENV_PATH, TOKEN_PATH
from logger import setup_logger, info, error, warning

DEFAULT_REDIRECT_URI = 'http://127.0.0.1:8080/callback'
POSTING_SCOPES = ['tweet.read', 'tweet.write', 'users.read', 'offline.access']

load_dotenv(ENV_PATH)

logger = setup_logger()

POSTING_CREDENTIALS_HELP = (
    "Posting requires user-context credentials (not the app-only Bearer_Token).\n"
    "  • OAuth 1.0a: OAuth1_Access_Token + Access_Token_Secret\n"
    "  • OAuth 2.0: complete PKCE flow via python setup_x_oauth2.py\n"
    "    (OAuth2 user tokens expire in ~2 hours; use offline.access + Refresh_Token)\n"
    "Docs: https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code"
)


def _first_env(*names):
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return None


def get_x_credentials():
    oauth1_access = _first_env(
        'OAuth1_Access_Token', 'TWITTER_ACCESS_TOKEN', 'X_ACCESS_TOKEN'
    )
    oauth1_secret = _first_env(
        'Access_Token_Secret', 'OAuth1_Access_Token_Secret',
        'X_ACCESS_TOKEN_SECRET', 'TWITTER_ACCESS_TOKEN_SECRET'
    )
    # Legacy .env files used Access_Token for OAuth1 before OAuth2 was added.
    legacy_access = _first_env('Access_Token')
    if not oauth1_access and legacy_access and oauth1_secret and legacy_access[0].isdigit():
        oauth1_access = legacy_access

    oauth2_access = _first_env(
        'OAuth2_Access_Token', 'X_OAUTH2_ACCESS_TOKEN', 'TWITTER_OAUTH2_ACCESS_TOKEN'
    )
    if not oauth2_access and legacy_access and not (legacy_access[0].isdigit() and '-' in legacy_access):
        oauth2_access = legacy_access

    return {
        'consumer_key': _first_env('Consumer_Key', 'X_API_KEY', 'TWITTER_API_KEY'),
        'consumer_secret': _first_env('Secret_Key', 'X_API_SECRET', 'TWITTER_API_KEY_SECRET'),
        'bearer_token': _first_env('Bearer_Token', 'X_BEARER_TOKEN', 'TWITTER_BEARER_TOKEN'),
        'client_id': _first_env('Client_ID', 'X_CLIENT_ID', 'TWITTER_CLIENT_ID'),
        'client_secret': _first_env('Client_Secret', 'X_CLIENT_SECRET', 'TWITTER_CLIENT_SECRET'),
        'redirect_uri': _first_env('Redirect_URI', 'X_REDIRECT_URI') or DEFAULT_REDIRECT_URI,
        'oauth2_access_token': oauth2_access,
        'oauth2_refresh_token': _first_env(
            'Refresh_Token', 'OAuth2_Refresh_Token', 'X_OAUTH2_REFRESH_TOKEN'
        ),
        'oauth1_access_token': oauth1_access,
        'oauth1_access_token_secret': oauth1_secret,
    }


def _auth_method():
    return (_first_env('X_AUTH_METHOD', 'AUTH_METHOD') or 'auto').lower()


def _oauth2_configured(creds):
    return bool(creds['client_id'] and creds['oauth2_access_token'])


def _oauth1_configured(creds):
    return bool(creds['oauth1_access_token'] and creds['oauth1_access_token_secret'])


def _detect_token_confusion(creds):
    if (
        creds['oauth2_access_token']
        and creds['bearer_token']
        and creds['oauth2_access_token'] == creds['bearer_token']
    ):
        raise ValueError(
            "OAuth2_Access_Token matches Bearer_Token. These are different credentials.\n"
            "Bearer_Token is app-only (read). OAuth2_Access_Token must come from the PKCE flow.\n"
            "Run: python setup_x_oauth2.py"
        )


def _validate_app_credentials(creds):
    _detect_token_confusion(creds)
    if not creds['bearer_token']:
        raise ValueError("X Bearer_Token is missing. Set Bearer_Token in _DATA/.env.")


def load_oauth2_token():
    if os.path.exists(TOKEN_PATH):
        with open(TOKEN_PATH, 'r') as f:
            return json.load(f)

    creds = get_x_credentials()
    if not creds['oauth2_access_token']:
        return None

    token = {'access_token': creds['oauth2_access_token']}
    if creds['oauth2_refresh_token']:
        token['refresh_token'] = creds['oauth2_refresh_token']
    # OAuth 2.0 user tokens from the portal are valid ~2 hours; avoid immediate refresh.
    token.setdefault('expires_at', time.time() + 7200)
    return token


def _oauth2_token_expired(token):
    if not token or 'expires_at' not in token:
        return False
    auth = OAuth2PKCEAuth(token=token)
    return auth.is_token_expired()


def save_oauth2_token(token):
    os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
    with open(TOKEN_PATH, 'w') as f:
        json.dump(token, f, indent=2)
    info(f"Saved OAuth 2.0 token to {TOKEN_PATH}")


def _build_oauth2_auth(creds, token):
    if not creds['client_id']:
        raise ValueError("Client_ID is missing from _DATA/.env.")

    return OAuth2PKCEAuth(
        client_id=creds['client_id'],
        client_secret=creds['client_secret'],
        redirect_uri=creds['redirect_uri'],
        token=token,
        scope=POSTING_SCOPES,
    )


def _ensure_fresh_oauth2_token(creds, token):
    auth = _build_oauth2_auth(creds, token)

    if _oauth2_token_expired(token):
        if not token.get('refresh_token'):
            raise ValueError(
                "OAuth 2.0 access token expired and no Refresh_Token is available. "
                "Re-authorize via setup_x_oauth2.py or update _DATA/.env."
            )
        if not creds['client_secret']:
            raise ValueError(
                "OAuth 2.0 token refresh requires Client_Secret in _DATA/.env."
            )
        info("OAuth 2.0 access token expired; refreshing...")
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            token = auth.refresh_token()
        save_oauth2_token(token)

    return token


def _refresh_oauth2_token(creds, token):
    if not token.get('refresh_token'):
        raise ValueError("Cannot refresh OAuth 2.0 token without Refresh_Token.")
    auth = _build_oauth2_auth(creds, token)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        token = auth.refresh_token()
    save_oauth2_token(token)
    return token


def _create_oauth2_client(creds, token):
    # OAuth2 user tokens must use access_token= (user context), NOT bearer_token= (app-only).
    # https://docs.x.com/xdks/python/authentication
    return Client(
        access_token=token['access_token'],
        token=token,
        client_id=creds['client_id'],
        client_secret=creds['client_secret'],
        redirect_uri=creds['redirect_uri'],
        scope=POSTING_SCOPES,
    )


def _create_oauth1_client(creds):
    oauth1 = OAuth1(
        api_key=creds['consumer_key'],
        api_secret=creds['consumer_secret'],
        callback='oob',
        access_token=creds['oauth1_access_token'],
        access_token_secret=creds['oauth1_access_token_secret'],
    )
    return Client(auth=oauth1)


def _create_oauth2_posting_client(creds):
    token = load_oauth2_token()
    if not token:
        raise ValueError(
            "OAuth 2.0 is not configured. Run python setup_x_oauth2.py to obtain "
            "user tokens via the Authorization Code + PKCE flow."
        )
    token = _ensure_fresh_oauth2_token(creds, token)
    return _create_oauth2_client(creds, token)


@lru_cache(maxsize=1)
def create_read_client():
    creds = get_x_credentials()
    _validate_app_credentials(creds)
    return Client(bearer_token=creds['bearer_token'])


def create_posting_client():
    creds = get_x_credentials()
    _validate_app_credentials(creds)
    method = _auth_method()

    if method == 'oauth2':
        if not _oauth2_configured(creds):
            raise ValueError(POSTING_CREDENTIALS_HELP)
        return _create_oauth2_posting_client(creds)

    if method == 'oauth1':
        if not _oauth1_configured(creds):
            raise ValueError(POSTING_CREDENTIALS_HELP)
        if not creds['consumer_key'] or not creds['consumer_secret']:
            raise ValueError(
                "OAuth 1.0a posting requires Consumer_Key and Secret_Key in _DATA/.env."
            )
        return _create_oauth1_client(creds)

    # auto: prefer OAuth 1.0a (long-lived), fall back to OAuth 2.0
    if _oauth1_configured(creds):
        if not creds['consumer_key'] or not creds['consumer_secret']:
            raise ValueError(
                "OAuth 1.0a posting requires Consumer_Key and Secret_Key in _DATA/.env."
            )
        return _create_oauth1_client(creds)

    if _oauth2_configured(creds):
        return _create_oauth2_posting_client(creds)

    raise ValueError(POSTING_CREDENTIALS_HELP)


def verify_oauth2_access():
    creds = get_x_credentials()
    _detect_token_confusion(creds)
    if not _oauth2_configured(creds):
        raise ValueError("OAuth2_Access_Token and Client_ID are required in _DATA/.env.")

    client = _create_oauth2_posting_client(creds)
    try:
        response = client.users.get_me()
    except Exception as e:
        message = str(e).lower()
        if '401' in message or 'unauthorized' in message or 'invalid' in message:
            raise ValueError(
                "OAuth 2.0 user token rejected by X. Per official docs, OAuth 2.0 user tokens "
                "must be obtained via Authorization Code + PKCE (not the app-only Bearer_Token), "
                "include scopes tweet.write users.read offline.access, and expire after ~2 hours.\n"
                "Run: python setup_x_oauth2.py\n"
                "Docs: https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code"
            ) from e
        raise

    username = None
    if response.data:
        username = getattr(response.data, 'username', None) or response.data.get('username')
    info(f"OAuth 2.0 posting access verified for @{username}" if username else "OAuth 2.0 posting access verified")
    return True


def _is_auth_error(exc):
    message = str(exc).lower()
    return any(
        marker in message
        for marker in ('401', 'unauthorized', 'invalid token', 'token expired')
    )


def verify_read_access():
    client = create_read_client()
    for page in client.posts.search_recent(query="#OTC", max_results=10):
        count = len(page.data) if page.data else 0
        info(f"X API read access verified ({count} recent posts matched #OTC)")
        return True
    return False


def verify_posting_access():
    try:
        client = create_posting_client()
        response = client.users.get_me()
    except Exception as e:
        message = str(e)
        if '401' in message or 'unauthorized' in message.lower():
            raise ValueError(
                "X rejected the posting credentials in _DATA/.env. "
                "Regenerate OAuth1 or OAuth2 tokens in the X Developer Console."
            ) from e
        raise

    username = None
    if response.data:
        username = getattr(response.data, 'username', None) or response.data.get('username')
    info(f"X API posting access verified for @{username}" if username else "X API posting access verified")
    return True


def post_post(text, reply_to_id=None):
    creds = get_x_credentials()
    token = load_oauth2_token()
    body = {'text': text}
    if reply_to_id:
        body['reply'] = {'in_reply_to_tweet_id': str(reply_to_id)}

    try:
        client = create_posting_client()
        response = client.posts.create(body)
        data = response.data if hasattr(response, 'data') else response.get('data')
        post_id = getattr(data, 'id', None) if data else None
        if post_id is None and isinstance(data, dict):
            post_id = data.get('id')
        if post_id:
            label = "reply" if reply_to_id else "Post"
            info(f"{label} created successfully (id={post_id}): {text[:50]}...")
            return str(post_id)
        error("Post created but no id returned in response")
        return None
    except ValueError as e:
        error(str(e))
        return None
    except Exception as e:
        if token and creds['client_id'] and _is_auth_error(e):
            try:
                info("Access token rejected; attempting OAuth 2.0 refresh...")
                token = _refresh_oauth2_token(creds, token)
                client = _create_oauth2_client(creds, token)
                response = client.posts.create(body)
                data = response.data if hasattr(response, 'data') else response.get('data')
                post_id = getattr(data, 'id', None) if data else None
                if post_id is None and isinstance(data, dict):
                    post_id = data.get('id')
                if post_id:
                    info(f"Post created after token refresh (id={post_id}): {text[:50]}...")
                    return str(post_id)
            except Exception as refresh_error:
                error(f"Error posting to X after token refresh: {refresh_error}")
                return None
        error(f"Error posting to X: {e}")
        return None
