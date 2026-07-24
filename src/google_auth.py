import json
import urllib.parse
import urllib.request

TOKEN_URL = "https://oauth2.googleapis.com/token"


def get_google_credentials(secrets_client, secret_name):
    resp = secrets_client.get_secret_value(SecretId=secret_name)
    return json.loads(resp["SecretString"])


def fetch_access_token(creds, urlopen=urllib.request.urlopen):
    data = urllib.parse.urlencode({
        "client_id": creds["client_id"],
        "client_secret": creds["client_secret"],
        "refresh_token": creds["refresh_token"],
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data)
    with urlopen(req) as resp:
        return json.loads(resp.read().decode())["access_token"]
