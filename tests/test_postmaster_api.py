import json
from datetime import date

from postmaster_api import build_stats_url, parse_traffic_stats, fetch_traffic_stats

SAMPLE = {
    "trafficStats": [
        {
            "name": "domains/example.com/trafficStats/20260721",
            "userReportedSpamRatio": 0.006,
            "domainReputation": "MEDIUM",
        },
        {
            "name": "domains/example.com/trafficStats/20260720",
            "userReportedSpamRatio": 0.001,
            "domainReputation": "HIGH",
        },
        {
            # low-volume day: no spam ratio reported
            "name": "domains/example.com/trafficStats/20260719",
            "domainReputation": "HIGH",
        },
    ]
}


def test_parse_sorts_ascending_and_extracts_fields():
    days = parse_traffic_stats(SAMPLE)
    assert [d["date"] for d in days] == [date(2026, 7, 19), date(2026, 7, 20), date(2026, 7, 21)]
    assert days[2]["spam_ratio"] == 0.006
    assert days[2]["reputation"] == "MEDIUM"
    assert days[0]["spam_ratio"] is None


def test_parse_empty_payload():
    assert parse_traffic_stats({}) == []


def test_build_stats_url():
    url = build_stats_url("example.com", date(2026, 7, 10), date(2026, 7, 24))
    assert url.startswith(
        "https://gmailpostmastertools.googleapis.com/v1/domains/example.com/trafficStats?"
    )
    assert "startDate.year=2026" in url
    assert "startDate.month=7" in url
    assert "startDate.day=10" in url
    assert "endDate.day=24" in url
    assert "pageSize=100" in url


def test_fetch_sends_bearer_token_and_parses():
    captured = {}

    class FakeResponse:
        def read(self):
            return json.dumps(SAMPLE).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req):
        captured["url"] = req.full_url
        captured["auth"] = req.get_header("Authorization")
        return FakeResponse()

    days = fetch_traffic_stats(
        "example.com", date(2026, 7, 10), date(2026, 7, 24), "tok123", urlopen=fake_urlopen
    )
    assert len(days) == 3
    assert captured["auth"] == "Bearer tok123"
    assert "trafficStats" in captured["url"]
