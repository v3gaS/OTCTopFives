#!/usr/bin/env python3
"""Diagnose OAuth 2.0 credentials against official X API requirements."""

from x_api import (
    create_read_client,
    get_x_credentials,
    verify_oauth2_access,
    verify_posting_access,
    verify_read_access,
)


def main():
    creds = get_x_credentials()
    print("=== X credential check ===")
    print(f"App Bearer_Token set:        {bool(creds['bearer_token'])}")
    print(f"OAuth1 configured:           {bool(creds['oauth1_access_token'] and creds['oauth1_access_token_secret'])}")
    print(f"OAuth2_Access_Token set:     {bool(creds['oauth2_access_token'])}")
    print(f"Refresh_Token set:           {bool(creds['oauth2_refresh_token'])}")
    print(f"Client_ID set:               {bool(creds['client_id'])}")
    print(f"Client_Secret set:           {bool(creds['client_secret'])}")
    if creds['oauth2_access_token'] and creds['bearer_token']:
        same = creds['oauth2_access_token'] == creds['bearer_token']
        print(f"OAuth2 token == Bearer token: {same}  (must be False)")

    print("\n=== App-only read (Bearer_Token) ===")
    try:
        verify_read_access()
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")

    print("\n=== OAuth 2.0 user context (OAuth2_Access_Token) ===")
    try:
        verify_oauth2_access()
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")

    print("\n=== Active posting client (auto: OAuth1 first) ===")
    try:
        verify_posting_access()
        print("OK")
    except Exception as e:
        print(f"FAIL: {e}")


if __name__ == '__main__':
    main()
