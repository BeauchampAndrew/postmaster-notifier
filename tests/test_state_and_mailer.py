import json

import config
import google_auth
import mailer
import state


class FakeSSM:
    class exceptions:
        class ParameterNotFound(Exception):
            pass

    def __init__(self):
        self.store = {}

    def get_parameter(self, Name):
        if Name not in self.store:
            raise self.exceptions.ParameterNotFound()
        return {"Parameter": {"Value": self.store[Name]}}

    def put_parameter(self, Name, Value, Type, Overwrite):
        assert Type == "String" and Overwrite is True
        self.store[Name] = Value


def test_get_param_missing_returns_none():
    assert state.get_param(FakeSSM(), "/x") is None


def test_put_then_get_roundtrip():
    ssm = FakeSSM()
    state.put_param(ssm, "/x", "2026-07-21")
    assert state.get_param(ssm, "/x") == "2026-07-21"


class FakeSES:
    def __init__(self):
        self.sent = []

    def send_email(self, **kwargs):
        self.sent.append(kwargs)


def test_send_email_builds_ses_call():
    ses = FakeSES()
    mailer.send_email(ses, "subj", "plain body", "<p>html body</p>")
    call = ses.sent[0]
    assert call["Source"] == config.SENDER
    assert call["Destination"] == {"ToAddresses": [config.RECIPIENT]}
    assert call["Message"]["Subject"]["Data"] == "subj"
    assert call["Message"]["Subject"]["Charset"] == "UTF-8"
    assert call["Message"]["Body"]["Text"]["Data"] == "plain body"
    assert call["Message"]["Body"]["Text"]["Charset"] == "UTF-8"
    assert call["Message"]["Body"]["Html"]["Data"] == "<p>html body</p>"
    assert call["Message"]["Body"]["Html"]["Charset"] == "UTF-8"


class FakeSecrets:
    def get_secret_value(self, SecretId):
        assert SecretId == "postmaster/google-oauth"
        return {"SecretString": json.dumps(
            {"client_id": "cid", "client_secret": "cs", "refresh_token": "rt"}
        )}


def test_get_google_credentials():
    creds = google_auth.get_google_credentials(FakeSecrets(), "postmaster/google-oauth")
    assert creds == {"client_id": "cid", "client_secret": "cs", "refresh_token": "rt"}


def test_fetch_access_token_posts_refresh_grant():
    captured = {}

    class FakeResponse:
        def read(self):
            return json.dumps({"access_token": "at-999", "expires_in": 3599}).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req):
        captured["url"] = req.full_url
        captured["body"] = req.data.decode()
        return FakeResponse()

    token = google_auth.fetch_access_token(
        {"client_id": "cid", "client_secret": "cs", "refresh_token": "rt"},
        urlopen=fake_urlopen,
    )
    assert token == "at-999"
    assert captured["url"] == "https://oauth2.googleapis.com/token"
    assert "grant_type=refresh_token" in captured["body"]
    assert "refresh_token=rt" in captured["body"]
