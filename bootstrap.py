"""First-run workspace setup — dirs, .env template, credential checks."""

import os
import shutil
import sys

from dotenv import load_dotenv, set_key

from config import DATA_DIR, ENV_EXAMPLE, ENV_PATH, LOGS_DIR

OAUTH1_KEYS = (
    ('Consumer_Key', ('Consumer_Key', 'X_API_KEY')),
    ('Secret_Key', ('Secret_Key', 'X_API_SECRET')),
    ('OAuth1_Access_Token', ('OAuth1_Access_Token',)),
    ('Access_Token_Secret', ('Access_Token_Secret', 'OAuth1_Access_Token_Secret')),
)


def _env_value(*names):
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None


def ensure_directories():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)


def ensure_env_file():
    """Copy .env.example → .env on first run if .env is missing."""
    if os.path.exists(ENV_PATH):
        return False
    if not os.path.exists(ENV_EXAMPLE):
        print(f"ERROR: Missing template {ENV_EXAMPLE}")
        sys.exit(1)
    shutil.copy(ENV_EXAMPLE, ENV_PATH)
    try:
        os.chmod(ENV_PATH, 0o600)
    except OSError:
        pass
    return True


def oauth1_configured():
    return all(_env_value(*aliases) for _, aliases in OAUTH1_KEYS)


def missing_oauth1_keys():
    missing = []
    for label, aliases in OAUTH1_KEYS:
        if not _env_value(*aliases):
            missing.append(label)
    return missing


def print_setup_instructions(created_env=False):
    print()
    print("=" * 60)
    print("  X OTC Top List Bot — first-time setup")
    print("  Posts as @play_wallst")
    print("=" * 60)
    if created_env:
        print(f"\nCreated {ENV_PATH} from .env.example")
    else:
        print(f"\nEdit {ENV_PATH} with your X Developer credentials.")

    missing = missing_oauth1_keys()
    has_app_keys = _env_value('Consumer_Key', 'X_API_KEY') and _env_value('Secret_Key', 'X_API_SECRET')
    has_user_tokens = _env_value('OAuth1_Access_Token') and _env_value(
        'Access_Token_Secret', 'OAuth1_Access_Token_Secret'
    )

    if has_app_keys and not has_user_tokens:
        print("\nApp keys found. Generate user posting tokens:")
        print("  python setup_x_oauth.py")
        print("\nThat opens X in your browser and saves tokens to _DATA/.env.")
    elif missing:
        print("\nAdd these to _DATA/.env (from developer.x.com → your app → Keys):")
        for key in missing:
            print(f"  {key}=")
        print("\nOr paste all four OAuth 1.0 values from the portal, then run:")
        print("  python test_oauth2.py")
    else:
        print("\nCredentials look incomplete. See docs/X_API_AUTHENTICATION.md")

    print("\nWhen ready:")
    print("  python test_oauth2.py   # verify")
    print("  python main.py          # start bot")
    print("=" * 60)
    print()


def write_oauth1_tokens(access_token, access_token_secret):
    """Persist OAuth 1.0 user tokens into _DATA/.env."""
    ensure_directories()
    if not os.path.exists(ENV_PATH):
        ensure_env_file()
    load_dotenv(ENV_PATH)
    set_key(ENV_PATH, 'OAuth1_Access_Token', access_token)
    set_key(ENV_PATH, 'Access_Token_Secret', access_token_secret)
    try:
        os.chmod(ENV_PATH, 0o600)
    except OSError:
        pass


def ensure_workspace():
    """Create dirs and .env from template if needed. Does not require credentials."""
    ensure_directories()
    return ensure_env_file()


def bootstrap(strict=True):
    """
    Prepare workspace on startup.
    strict=True (main.py): exit with setup instructions if OAuth 1.0 not configured.
    """
    created_env = ensure_workspace()
    load_dotenv(ENV_PATH, override=True)

    if strict and not oauth1_configured():
        print_setup_instructions(created_env=created_env)
        sys.exit(1)

    return created_env
