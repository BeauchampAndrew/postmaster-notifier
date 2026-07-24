import importlib


def test_defaults(monkeypatch):
    monkeypatch.delenv("DOMAIN", raising=False)
    import config
    importlib.reload(config)
    assert config.DOMAIN == "example.com"
    assert config.SPAM_ALERT_THRESHOLD == 0.005  # 0.5% expressed as a fraction
    assert config.SENDER == "alerts@example.com"
    assert config.RECIPIENT == "you@example.com"
    assert config.GOOGLE_SECRET_NAME == "postmaster/google-oauth"
    assert config.STALE_DAYS == 4
    assert config.LAST_CHECKED_PARAM == "/postmaster-notifier/last-checked-date"
    assert config.LAST_STALE_PARAM == "/postmaster-notifier/last-stale-alert-date"


def test_env_override(monkeypatch):
    monkeypatch.setenv("DOMAIN", "mydomain.io")
    monkeypatch.setenv("SPAM_THRESHOLD_PERCENT", "0.3")
    import config
    importlib.reload(config)
    assert config.DOMAIN == "mydomain.io"
    assert config.SPAM_ALERT_THRESHOLD == 0.003
    monkeypatch.undo()
    importlib.reload(config)  # restore defaults so later test modules see example.com
