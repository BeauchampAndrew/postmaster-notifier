from datetime import date

import config
from daily_check import (
    find_breaches,
    find_new_days,
    format_alert_email,
    format_stale_email,
    is_stale,
    pct,
    run_daily_check,
)


def day(y, m, d, ratio, rep="HIGH"):
    return {"date": date(y, m, d), "spam_ratio": ratio, "reputation": rep}


DAYS = [
    day(2026, 7, 18, 0.001),
    day(2026, 7, 19, None),          # low-volume day
    day(2026, 7, 20, 0.002),
    day(2026, 7, 21, 0.0062, "MEDIUM"),
]


def test_find_new_days_none_returns_all():
    assert find_new_days(DAYS, None) == DAYS


def test_find_new_days_filters_seen():
    assert [d["date"].day for d in find_new_days(DAYS, date(2026, 7, 19))] == [20, 21]


def test_find_breaches_at_and_above_threshold_ignores_none():
    assert find_breaches(DAYS, 0.005) == [DAYS[3]]
    assert find_breaches([day(2026, 7, 22, 0.005)], 0.005) != []  # >= is inclusive
    assert find_breaches([DAYS[1]], 0.0) == []                    # None never breaches


def test_is_stale():
    assert is_stale([], date(2026, 7, 24), 4) is True
    assert is_stale(DAYS, date(2026, 7, 25), 4) is True   # newest 7/21, 4 days old
    assert is_stale(DAYS, date(2026, 7, 24), 4) is False  # 3 days old: normal lag


def test_pct():
    assert pct(0.0062) == "0.62%"
    assert pct(None) == "—"


def test_format_alert_email():
    subject, text, html = format_alert_email([DAYS[3]], DAYS)
    assert subject == "🚨 example.com spam rate 0.62% on 2026-07-21"
    assert "0.62%" in text and "0.62%" in html
    assert config.POSTMASTER_URL in html
    assert "2026-07-18" in html  # trailing context table


def test_format_alert_email_multi_day_breach():
    breach_older = day(2026, 7, 20, 0.0081)
    breach_newer = day(2026, 7, 21, 0.0062, "MEDIUM")
    all_days = [day(2026, 7, 18, 0.001), day(2026, 7, 19, None), breach_older, breach_newer]
    subject, text, html = format_alert_email([breach_older, breach_newer], all_days)
    assert subject == "🚨 example.com spam rate 0.81% on 2026-07-20"
    assert "0.62%" in text and "0.81%" in text


def test_format_stale_email():
    subject, text, html = format_stale_email(date(2026, 7, 20), date(2026, 7, 25))
    assert subject == "⚠️ example.com Postmaster data is stale"
    assert "2026-07-20" in text
    subject2, text2, _ = format_stale_email(None, date(2026, 7, 25))
    assert "no data" in text2.lower()


class Runner:
    """Wires run_daily_check with in-memory state + captured sends."""

    def __init__(self, params=None):
        self.params = params or {}
        self.sent = []

    def run(self, days, today):
        return run_daily_check(
            days, today,
            get_param_fn=self.params.get,
            put_param_fn=self.params.__setitem__,
            send_fn=lambda s, t, h: self.sent.append(s),
        )


def test_breach_sends_alert_and_advances_state():
    r = Runner({config.LAST_CHECKED_PARAM: "2026-07-19"})
    result = r.run(DAYS, date(2026, 7, 24))
    assert result["alert_sent"] is True
    assert len(r.sent) == 1 and r.sent[0].startswith("🚨")
    assert r.params[config.LAST_CHECKED_PARAM] == "2026-07-21"


def test_already_seen_breach_not_realerted():
    r = Runner({config.LAST_CHECKED_PARAM: "2026-07-21"})
    result = r.run(DAYS, date(2026, 7, 24))
    assert result["alert_sent"] is False and r.sent == []
    assert r.params[config.LAST_CHECKED_PARAM] == "2026-07-21"  # unchanged


def test_no_breach_no_alert_but_state_advances():
    r = Runner()
    result = r.run(DAYS[:3], date(2026, 7, 23))
    assert result["alert_sent"] is False and r.sent == []
    assert r.params[config.LAST_CHECKED_PARAM] == "2026-07-20"


def test_stale_data_sends_stale_alert_once():
    r = Runner({config.LAST_CHECKED_PARAM: "2026-07-21"})
    result = r.run(DAYS, date(2026, 7, 26))
    assert result["stale_alert_sent"] is True
    assert r.sent == ["⚠️ example.com Postmaster data is stale"]
    # second run same staleness: throttled
    result2 = r.run(DAYS, date(2026, 7, 27))
    assert result2["stale_alert_sent"] is False
    assert len(r.sent) == 1
