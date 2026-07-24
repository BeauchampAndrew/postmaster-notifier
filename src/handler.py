from datetime import date, timedelta

import config
import daily_check
import google_auth
import mailer
import postmaster_api
import state
import weekly_recap

VALID_MODES = ("daily-check", "weekly-recap")


def validate_mode(event):
    mode = event.get("mode")
    if mode not in VALID_MODES:
        raise ValueError(f"unknown mode: {mode!r} (expected one of {VALID_MODES})")
    return mode


def lambda_handler(event, context):
    import boto3

    mode = validate_mode(event)
    secrets = boto3.client("secretsmanager")
    ssm = boto3.client("ssm")
    ses = boto3.client("ses")

    creds = google_auth.get_google_credentials(secrets, config.GOOGLE_SECRET_NAME)
    token = google_auth.fetch_access_token(creds)
    today = date.today()
    days = postmaster_api.fetch_traffic_stats(
        config.DOMAIN, today - timedelta(days=14), today, token
    )

    def send(subject, text, html):
        mailer.send_email(ses, subject, text, html)

    if mode == "daily-check":
        result = daily_check.run_daily_check(
            days, today,
            get_param_fn=lambda name: state.get_param(ssm, name),
            put_param_fn=lambda name, value: state.put_param(ssm, name, value),
            send_fn=send,
        )
    else:
        result = weekly_recap.run_weekly_recap(days, today, send_fn=send)

    print(result)
    return result
