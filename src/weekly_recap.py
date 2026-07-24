import config
from daily_check import pct, render_table


def split_weeks(days):
    return days[-7:], days[-14:-7]


def avg_spam(days):
    vals = [d["spam_ratio"] for d in days if d["spam_ratio"] is not None]
    return sum(vals) / len(vals) if vals else None


def format_recap_email(this_week, last_week, today):
    if not this_week:
        subject = f"📬 {config.DOMAIN} weekly Postmaster recap — no data"
        body = (
            "Postmaster returned no data for the last 14 days. "
            f"Check {config.POSTMASTER_URL}."
        )
        return subject, body, f"<p>{body}</p>"

    start, end = this_week[0]["date"], this_week[-1]["date"]
    subject = (
        f"📬 {config.DOMAIN} weekly Postmaster recap — "
        f"{start.isoformat()} to {end.isoformat()}"
    )

    this_avg, last_avg = avg_spam(this_week), avg_spam(last_week)
    if last_avg is None:
        wow = "No prior week of data to compare against."
    elif this_avg is None:
        wow = (
            "No measurable spam data this week (all days below Gmail's volume "
            f"threshold); last week averaged {pct(last_avg)}."
        )
    else:
        direction = "up" if this_avg > last_avg else "down or flat"
        wow = (
            f"Average spam rate {pct(this_avg)} vs {pct(last_avg)} last week "
            f"({direction})."
        )

    rep_now = this_week[-1]["reputation"]
    rep_prev = last_week[-1]["reputation"] if last_week else None
    if rep_prev and rep_now != rep_prev:
        rep_note = f"Domain reputation changed: {rep_prev} → {rep_now}."
    else:
        rep_note = f"Domain reputation: {rep_now or '—'}."

    lag_note = (
        f"Data available through {end.isoformat()} "
        f"(Postmaster lags 2-3 days behind today, {today.isoformat()})."
    )

    day_lines = "\n".join(
        f"  {d['date'].isoformat()}: {pct(d['spam_ratio'])} ({d['reputation'] or '—'})"
        for d in this_week
    )
    text = (
        f"Weekly Postmaster recap for {config.DOMAIN}\n\n"
        f"{day_lines}\n\n{wow}\n{rep_note}\n{lag_note}\n\n"
        f"Postmaster Tools: {config.POSTMASTER_URL}\n"
    )
    html = (
        f"<h2>Weekly Postmaster recap — {config.DOMAIN}</h2>"
        f"{render_table(this_week)}"
        f"<p>{wow}</p><p>{rep_note}</p>"
        f"<p style='color:#6b7280'>{lag_note}</p>"
        f"<p><a href='{config.POSTMASTER_URL}'>Open Postmaster Tools</a></p>"
    )
    return subject, text, html


def run_weekly_recap(days, today, send_fn):
    this_week, last_week = split_weeks(days)
    subject, text, html = format_recap_email(this_week, last_week, today)
    send_fn(subject, text, html)
    return {
        "mode": "weekly-recap",
        "days_in_week": len(this_week),
        "recap_sent": True,
    }
