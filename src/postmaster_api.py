import json
import urllib.request
from datetime import datetime
from urllib.parse import urlencode

API_BASE = "https://gmailpostmastertools.googleapis.com/v1"


def build_stats_url(domain, start_date, end_date):
    params = {
        "startDate.year": start_date.year,
        "startDate.month": start_date.month,
        "startDate.day": start_date.day,
        "endDate.year": end_date.year,
        "endDate.month": end_date.month,
        "endDate.day": end_date.day,
        "pageSize": 100,
    }
    return f"{API_BASE}/domains/{domain}/trafficStats?{urlencode(params)}"


def parse_traffic_stats(payload):
    days = []
    for stat in payload.get("trafficStats", []):
        raw = stat["name"].rsplit("/", 1)[-1]
        days.append({
            "date": datetime.strptime(raw, "%Y%m%d").date(),
            "spam_ratio": stat.get("userReportedSpamRatio"),
            "reputation": stat.get("domainReputation"),
        })
    days.sort(key=lambda d: d["date"])
    return days


def fetch_traffic_stats(domain, start_date, end_date, access_token,
                        urlopen=urllib.request.urlopen):
    req = urllib.request.Request(
        build_stats_url(domain, start_date, end_date),
        headers={"Authorization": f"Bearer {access_token}"},
    )
    with urlopen(req) as resp:
        payload = json.loads(resp.read().decode())
    return parse_traffic_stats(payload)
