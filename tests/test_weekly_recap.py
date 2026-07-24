from datetime import date, timedelta

from weekly_recap import avg_spam, format_recap_email, run_weekly_recap, split_weeks


def make_days(n, end=date(2026, 7, 21), ratio=0.001, rep="HIGH"):
    start = end - timedelta(days=n - 1)
    return [
        {"date": start + timedelta(days=i), "spam_ratio": ratio, "reputation": rep}
        for i in range(n)
    ]


def test_split_weeks_full():
    days = make_days(14)
    this_week, last_week = split_weeks(days)
    assert len(this_week) == 7 and len(last_week) == 7
    assert this_week[-1]["date"] == date(2026, 7, 21)
    assert last_week[-1]["date"] == date(2026, 7, 14)


def test_split_weeks_partial_data():
    days = make_days(9)
    this_week, last_week = split_weeks(days)
    assert len(this_week) == 7 and len(last_week) == 2


def test_avg_spam_ignores_none():
    days = make_days(3)
    days[1]["spam_ratio"] = None
    assert avg_spam(days) == 0.001
    assert avg_spam([]) is None
    assert avg_spam([{"date": date(2026, 7, 1), "spam_ratio": None, "reputation": None}]) is None


def test_format_recap_email_week_over_week():
    this_week = make_days(7, end=date(2026, 7, 21), ratio=0.002, rep="MEDIUM")
    last_week = make_days(7, end=date(2026, 7, 14), ratio=0.001, rep="HIGH")
    subject, text, html = format_recap_email(this_week, last_week, date(2026, 7, 24))
    assert subject == "📬 example.com weekly Postmaster recap — 2026-07-15 to 2026-07-21"
    assert "0.20%" in html and "0.10%" in html      # both weekly averages shown
    assert "MEDIUM" in html and "HIGH" in html      # reputation change visible
    assert "2026-07-21" in html                     # data-through note
    assert "0.20%" in text


def test_format_recap_email_this_week_all_below_threshold():
    this_week = make_days(7, end=date(2026, 7, 21), ratio=None)
    last_week = make_days(7, end=date(2026, 7, 14), ratio=0.0015, rep="HIGH")
    subject, text, html = format_recap_email(this_week, last_week, date(2026, 7, 24))
    assert "No measurable spam data this week" in text
    assert "0.15%" in text
    assert "down or flat" not in text


def test_format_recap_email_no_prior_week():
    this_week = make_days(5)
    subject, text, html = format_recap_email(this_week, [], date(2026, 7, 24))
    assert "no prior week" in text.lower() or "no prior week" in html.lower()


def test_run_weekly_recap_sends_even_with_no_data():
    sent = []
    result = run_weekly_recap([], date(2026, 7, 27), lambda s, t, h: sent.append(s))
    assert result["recap_sent"] is True and len(sent) == 1


def test_run_weekly_recap_sends_recap():
    sent = []
    result = run_weekly_recap(make_days(14), date(2026, 7, 24), lambda s, t, h: sent.append(s))
    assert result["days_in_week"] == 7
    assert sent[0].startswith("📬")
