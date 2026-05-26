#!/usr/bin/env python3
"""
One-time OAuth 1.0a setup for user-context posting credentials.

Generates Access_Token and Access_Token_Secret for _DATA/.env using the
Consumer_Key and Secret_Key already stored there.

Docs: https://docs.x.com/xdks/python/authentication
"""

import os
import webbrowser

from dotenv import load_dotenv
from xdk.oauth1_auth import OAuth1

from bootstrap import ensure_workspace, write_oauth1_tokens
from config import ENV_PATH

ensure_workspace()
load_dotenv(ENV_PATH)


def main():
    api_key = os.getenv('Consumer_Key') or os.getenv('X_API_KEY')
    api_secret = os.getenv('Secret_Key') or os.getenv('X_API_SECRET')

    if not api_key or not api_secret:
        raise SystemExit(
            "Missing Consumer_Key and Secret_Key in _DATA/.env before running OAuth setup."
        )

    oauth1 = OAuth1(
        api_key=api_key,
        api_secret=api_secret,
        callback='oob',
    )

    oauth1.get_request_token()
    auth_url = oauth1.get_authorization_url(login_with_x=True)
    print("Open this URL in your browser and authorize the app:\n")
    print(auth_url)
    print()
    webbrowser.open(auth_url)

    oauth_verifier = input("Enter the PIN shown after authorization: ").strip()
    access_token = oauth1.get_access_token(oauth_verifier)

    write_oauth1_tokens(access_token.access_token, access_token.access_token_secret)

    print("\nSaved to _DATA/.env:")
    print(f"  OAuth1_Access_Token=...")
    print(f"  Access_Token_Secret=...")
    print("\nVerify and start the bot:")
    print("  python test_oauth2.py")
    print("  python main.py")


if __name__ == '__main__':
    main()
