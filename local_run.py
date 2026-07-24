"""Dry-run the notifier locally: hits the real Postmaster API, prints emails.

Usage:
  .venv/bin/python local_run.py --mode daily-check
  .venv/bin/python local_run.py --mode weekly-recap

Reads config.env for your domain and region. Requires AWS credentials (for
Secrets Manager) and the postmaster/google-oauth secret to exist. Never
sends email and never writes SSM state.
"""
import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, "src")

import boto3


def load_config_env(path="config.env"):
    """Load KEY=VALUE lines from config.env into os.environ (no overrides)."""
    if not os.path.exists(path):
        return
    mapping = {"SENDER_EMAIL": "SENDER", "RECIPIENT_EMAIL": "RECIPIENT"}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = mapping.get(key.strip(), key.strip())
            os.environ.setdefault(key, value.strip())


load_config_env()

import config  # noqa: E402  (must import after config.env is loaded)
import daily_check  # noqa: E402
import google_auth  # noqa: E402
import postmaster_api  # noqa: E402
import weekly_recap  # noqa: E402


def print_email(subject, text, html):
    print("=" * 70)
    print(f"SUBJECT: {subject}")
    print("-" * 70)
    print(text)
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True, choices=["daily-check", "weekly-recap"])
    args = parser.parse_args()

    region = os.environ.get("AWS_REGION", "us-east-1")
    secrets = boto3.client("secretsmanager", region_name=region)
    creds = google_auth.get_google_credentials(secrets, config.GOOGLE_SECRET_NAME)
    token = google_auth.fetch_access_token(creds)
    today = date.today()
    days = postmaster_api.fetch_traffic_stats(
        config.DOMAIN, today - timedelta(days=14), today, token
    )
    print(f"Fetched {len(days)} days of data for {config.DOMAIN}:")
    for d in days:
        print(f"  {d['date']}: spam={daily_check.pct(d['spam_ratio'])} rep={d['reputation']}")
    print()

    fake_state = {}
    if args.mode == "daily-check":
        result = daily_check.run_daily_check(
            days, today,
            get_param_fn=fake_state.get,
            put_param_fn=fake_state.__setitem__,
            send_fn=print_email,
        )
    else:
        result = weekly_recap.run_weekly_recap(days, today, send_fn=print_email)
    print(f"Result: {result}")


if __name__ == "__main__":
    main()
