import os

DOMAIN = os.environ.get("DOMAIN", "example.com")
# Threshold is expressed as a percent (0.5 = 0.5%); Postmaster reports fractions.
SPAM_ALERT_THRESHOLD = float(os.environ.get("SPAM_THRESHOLD_PERCENT", "0.5")) / 100
SENDER = os.environ.get("SENDER", "alerts@example.com")
RECIPIENT = os.environ.get("RECIPIENT", "you@example.com")
GOOGLE_SECRET_NAME = os.environ.get("GOOGLE_SECRET_NAME", "postmaster/google-oauth")
STALE_DAYS = int(os.environ.get("STALE_DAYS", "4"))
LAST_CHECKED_PARAM = "/postmaster-notifier/last-checked-date"
LAST_STALE_PARAM = "/postmaster-notifier/last-stale-alert-date"
POSTMASTER_URL = "https://postmaster.google.com/managedomains"
