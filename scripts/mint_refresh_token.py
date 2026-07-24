"""One-time: mint a Google OAuth refresh token with the postmaster.readonly
scope and store it in Secrets Manager as postmaster/google-oauth.

Usage: .venv/bin/python scripts/mint_refresh_token.py
Reads GOOGLE_CLIENT_SECRET_PATH and AWS_REGION from config.env (or the
environment). Opens a browser for consent with the Google account that has
your domain in Postmaster Tools, captures the redirect on localhost:8765,
exchanges the code, writes the secret.
"""
import http.server
import json
import os
import threading
import urllib.parse
import urllib.request
import webbrowser

import boto3

SCOPE = "https://www.googleapis.com/auth/postmaster.readonly"
REDIRECT_PORT = 8765
REDIRECT_URI = f"http://localhost:{REDIRECT_PORT}"
SECRET_NAME = "postmaster/google-oauth"

auth_code_holder = {}


def load_config_env(path="config.env"):
    """Load KEY=VALUE lines from config.env into os.environ (no overrides)."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        auth_code_holder["code"] = query.get("code", [None])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<h2>Done. You can close this tab.</h2>")

    def log_message(self, *args):
        pass


def main():
    load_config_env()
    client_secret_path = os.path.expanduser(
        os.environ.get("GOOGLE_CLIENT_SECRET_PATH", "./client_secret.json")
    )
    region = os.environ.get("AWS_REGION", "us-east-1")

    if not os.path.exists(client_secret_path):
        raise SystemExit(
            f"OAuth client file not found at {client_secret_path}. "
            "Download it from Google Cloud Console (see docs/google-setup.md) "
            "and set GOOGLE_CLIENT_SECRET_PATH in config.env."
        )
    with open(client_secret_path) as f:
        cfg = json.load(f)
    client = cfg.get("installed") or cfg.get("web")
    client_id, client_secret = client["client_id"], client["client_secret"]

    params = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",  # force a refresh token even if previously consented
    })
    url = f"https://accounts.google.com/o/oauth2/v2/auth?{params}"

    server = http.server.HTTPServer(("localhost", REDIRECT_PORT), Handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    print(
        "Opening browser. Log in with the Google account that has your domain "
        f"in Postmaster Tools:\n{url}\n"
    )
    webbrowser.open(url)
    thread.join(timeout=300)
    server.server_close()

    code = auth_code_holder.get("code")
    if not code:
        raise SystemExit("No auth code received within 5 minutes.")

    data = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data)
    with urllib.request.urlopen(req) as resp:
        tokens = json.loads(resp.read().decode())
    refresh_token = tokens.get("refresh_token")
    if not refresh_token:
        raise SystemExit(f"No refresh token in response (keys: {sorted(tokens.keys())})")

    secret_value = json.dumps({
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
    })
    sm = boto3.client("secretsmanager", region_name=region)
    try:
        sm.create_secret(
            Name=SECRET_NAME,
            SecretString=secret_value,
            Description="PostmasterNotifier - Google OAuth refresh token for Postmaster API",
        )
        print(f"Created secret {SECRET_NAME}")
    except sm.exceptions.ResourceExistsException:
        sm.put_secret_value(SecretId=SECRET_NAME, SecretString=secret_value)
        print(f"Updated existing secret {SECRET_NAME}")


if __name__ == "__main__":
    main()
