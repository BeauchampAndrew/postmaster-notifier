from datetime import date

import config


def find_new_days(days, last_checked):
    if last_checked is None:
        return list(days)
    return [d for d in days if d["date"] > last_checked]


def find_breaches(days, threshold):
    return [d for d in days if d["spam_ratio"] is not None and d["spam_ratio"] >= threshold]


def is_stale(days, today, stale_days):
    if not days:
        return True
    newest = max(d["date"] for d in days)
    return (today - newest).days >= stale_days


def pct(ratio):
    return "—" if ratio is None else f"{ratio * 100:.2f}%"


def render_table(days):
    rows = "".join(
        f"<tr><td style='padding:4px 12px'>{d['date'].isoformat()}</td>"
        f"<td style='padding:4px 12px'>{pct(d['spam_ratio'])}</td>"
        f"<td style='padding:4px 12px'>{d['reputation'] or '—'}</td></tr>"
        for d in days
    )
    return (
        "<table style='border-collapse:collapse;font-family:monospace'>"
        "<tr><th style='padding:4px 12px;text-align:left'>Date</th>"
        "<th style='padding:4px 12px;text-align:left'>Spam rate</th>"
        "<th style='padding:4px 12px;text-align:left'>Reputation</th></tr>"
        f"{rows}</table>"
    )


def format_alert_email(breaches, all_days):
    worst = max(breaches, key=lambda d: d["spam_ratio"])
    subject = (
        f"🚨 {config.DOMAIN} spam rate {pct(worst['spam_ratio'])} "
        f"on {worst['date'].isoformat()}"
    )
    context = all_days[-7:]
    breach_lines = "\n".join(
        f"  {d['date'].isoformat()}: {pct(d['spam_ratio'])}" for d in breaches
    )
    context_lines = "\n".join(
        f"  {d['date'].isoformat()}: {pct(d['spam_ratio'])} ({d['reputation'] or '—'})"
        for d in context
    )
    text = (
        f"Spam complaint rate for {config.DOMAIN} crossed "
        f"{pct(config.SPAM_ALERT_THRESHOLD)}.\n\n"
        f"Days over threshold:\n{breach_lines}\n\n"
        f"Trailing week:\n{context_lines}\n\n"
        f"Postmaster Tools: {config.POSTMASTER_URL}\n"
    )
    html = (
        f"<h2>Spam rate spike on {config.DOMAIN}</h2>"
        f"<p>Spam complaint rate crossed <strong>{pct(config.SPAM_ALERT_THRESHOLD)}</strong> "
        f"(worst day: <strong>{pct(worst['spam_ratio'])}</strong> on {worst['date'].isoformat()}).</p>"
        f"<h3>Trailing week</h3>{render_table(context)}"
        f"<p><a href='{config.POSTMASTER_URL}'>Open Postmaster Tools</a></p>"
    )
    return subject, text, html


def format_stale_email(newest, today):
    subject = f"⚠️ {config.DOMAIN} Postmaster data is stale"
    if newest is None:
        detail = "Postmaster returned no data for the last 14 days."
    else:
        detail = (
            f"Newest available data is {newest.isoformat()} "
            f"({(today - newest).days} days old). Normal lag is 2-3 days."
        )
    text = (
        f"{detail}\n\nThe daily spike check can't see recent days. "
        f"Check {config.POSTMASTER_URL} and the Lambda logs.\n"
    )
    html = (
        f"<h2>Postmaster data is stale for {config.DOMAIN}</h2><p>{detail}</p>"
        f"<p>The daily spike check can't see recent days. "
        f"<a href='{config.POSTMASTER_URL}'>Open Postmaster Tools</a> and check the Lambda logs.</p>"
    )
    return subject, text, html


def _parse_iso(value):
    return date.fromisoformat(value) if value else None


def run_daily_check(days, today, get_param_fn, put_param_fn, send_fn):
    last_checked = _parse_iso(get_param_fn(config.LAST_CHECKED_PARAM))
    new_days = find_new_days(days, last_checked)
    breaches = find_breaches(new_days, config.SPAM_ALERT_THRESHOLD)

    alert_sent = False
    if breaches:
        subject, text, html = format_alert_email(breaches, days)
        send_fn(subject, text, html)
        alert_sent = True
    if new_days:
        put_param_fn(config.LAST_CHECKED_PARAM, new_days[-1]["date"].isoformat())

    stale_alert_sent = False
    if is_stale(days, today, config.STALE_DAYS):
        newest = max((d["date"] for d in days), default=None)
        marker = newest.isoformat() if newest else "none"
        if get_param_fn(config.LAST_STALE_PARAM) != marker:
            subject, text, html = format_stale_email(newest, today)
            send_fn(subject, text, html)
            put_param_fn(config.LAST_STALE_PARAM, marker)
            stale_alert_sent = True

    return {
        "mode": "daily-check",
        "new_days": len(new_days),
        "breaches": len(breaches),
        "alert_sent": alert_sent,
        "stale_alert_sent": stale_alert_sent,
    }
