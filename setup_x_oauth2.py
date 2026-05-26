#!/usr/bin/env python3
"""
One-time OAuth 2.0 PKCE setup for user-context posting credentials.

Uses Client_ID and Client_Secret from _DATA/.env and saves tokens to
_DATA/x_oauth2_token.json for automatic refresh (offline.access scope).

Register this redirect URI in the X Developer Console:
  http://127.0.0.1:8080/callback

Docs: https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code
"""

import http.server
import os
import socketserver
import threading
import urllib.parse
import webbrowser

from dotenv import load_dotenv
from xdk.oauth2_auth import OAuth2PKCEAuth

from config import ENV_PATH
from x_api import DEFAULT_REDIRECT_URI, POSTING_SCOPES, TOKEN_PATH, save_oauth2_token
DEFAULT_PORT = 8080

load_dotenv(ENV_PATH)

auth_code = None
auth_error = None


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code, auth_error
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path != '/callback':
            self.send_response(404)
            self.end_headers()
            return

        if 'code' in params:
            auth_code = params['code'][0]
            body = (
                b'<html><body><h1>Authorization successful</h1>'
                b'<p>You can close this window and return to the terminal.</p></body></html>'
            )
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(body)
            return

        auth_error = params.get('error_description', params.get('error', ['Unknown error']))[0]
        body = f'<html><body><h1>Authorization failed</h1><p>{auth_error}</p></body></html>'.encode()
        self.send_response(400)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


def _wait_for_callback(port):
    with socketserver.TCPServer(('127.0.0.1', port), CallbackHandler) as httpd:
        httpd.timeout = 1
        while auth_code is None and auth_error is None:
            httpd.handle_request()


def main():
    client_id = os.getenv('Client_ID') or os.getenv('X_CLIENT_ID')
    client_secret = os.getenv('Client_Secret') or os.getenv('X_CLIENT_SECRET')
    redirect_uri = os.getenv('Redirect_URI') or os.getenv('X_REDIRECT_URI') or DEFAULT_REDIRECT_URI
    parsed_redirect = urllib.parse.urlparse(redirect_uri)
    port = parsed_redirect.port or DEFAULT_PORT

    if not client_id:
        raise SystemExit("Missing Client_ID in _DATA/.env.")
    if not client_secret:
        raise SystemExit("Missing Client_Secret in _DATA/.env.")

    if redirect_uri != DEFAULT_REDIRECT_URI:
        print(f"Using redirect URI: {redirect_uri}")
    else:
        print(
            "Make sure this callback URL is registered in the X Developer Console:\n"
            f"  {redirect_uri}\n"
        )

    auth = OAuth2PKCEAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=POSTING_SCOPES,
    )

    auth_url = auth.get_authorization_url()
    print("Opening browser for X authorization...\n")
    print(auth_url)
    print()
    webbrowser.open(auth_url)

    print(f"Waiting for callback on {redirect_uri} ...")
    server_thread = threading.Thread(target=_wait_for_callback, args=(port,), daemon=True)
    server_thread.start()
    server_thread.join(timeout=300)

    if auth_error:
        raise SystemExit(f"Authorization failed: {auth_error}")
    if not auth_code:
        raise SystemExit("Timed out waiting for OAuth callback.")

    token = auth.exchange_code(auth_code)
    save_oauth2_token(token)

    print("\nOAuth 2.0 setup complete.")
    print(f"Token saved to: {TOKEN_PATH}")
    print("\nOptional: add these to _DATA/.env for backup:")
    print(f"OAuth2_Access_Token={token['access_token']}")
    if token.get('refresh_token'):
        print(f"Refresh_Token={token['refresh_token']}")
    print("\nTo force OAuth 2.0 posting: X_AUTH_METHOD=oauth2")
    print("Then run: python main.py")


if __name__ == '__main__':
    main()
