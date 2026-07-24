# Postmaster Notifier

Email alerts when your domain's Gmail spam complaint rate spikes, plus a weekly deliverability recap. Runs on AWS Lambda, pulls from the [Google Postmaster Tools API](https://developers.google.com/gmail/postmaster), and costs about $0/month (everything fits in the AWS free tier).

**Watch the walkthrough:** [VIDEO LINK COMING SOON]

## What you get

- **Spike alerts.** Every morning the Lambda checks the latest Postmaster data. If any new day's user-reported spam rate crosses your threshold (default 0.5%), you get an email naming the day, the rate, and the trailing week for context. Each day is alerted on at most once.
- **Weekly recap.** Monday mornings you get a table of the past week's daily spam rates and domain reputation, with a week-over-week comparison.
- **Stale-data guard.** Postmaster data normally lags 2-3 days. If it goes 4+ days without a new day, you get a heads-up instead of silence.

## Architecture

```mermaid
flowchart LR
    EB[EventBridge crons<br/>daily + Monday] --> L[Lambda<br/>postmaster-notifier]
    L -->|refresh token| SM[Secrets Manager]
    L -->|traffic stats| PM[Postmaster Tools API]
    L -->|dedupe state| SSM[SSM Parameter Store]
    L -->|alert / recap| SES[SES] --> You[Your inbox]
```

One Python 3.12 Lambda with zero external dependencies (stdlib + boto3, which Lambda ships with). Two EventBridge rules invoke it with different payloads: `{"mode": "daily-check"}` daily at 13:00 UTC and `{"mode": "weekly-recap"}` Mondays at 12:00 UTC. State lives in two SSM parameters, so there's no database.

## Setup

You need three things before deploying. Each has a short guide:

1. **[Google setup](docs/google-setup.md)**: your domain verified in Postmaster Tools, a Google Cloud OAuth client, and the Postmaster API enabled. Ends with running `scripts/mint_refresh_token.py` once.
2. **[AWS setup](docs/aws-setup.md)**: CLI credentials and a verified SES sender.
3. **[Deploy](docs/deploy.md)**: copy `config.env.example` to `config.env`, fill in your values, run `./deploy.sh`, and smoke-test.

## Local development

```bash
python3 -m venv .venv && .venv/bin/pip install pytest boto3
.venv/bin/pytest                                  # unit tests, no AWS or network needed
.venv/bin/python local_run.py --mode daily-check  # dry run against the real API, prints instead of emailing
```

## Repo layout

```
src/               Lambda source (config, API client, auth, check logic, email formatting)
infra/template.yaml  CloudFormation stack: Lambda, IAM role, two EventBridge crons
deploy.sh          zip -> S3 -> cloudformation deploy, driven by config.env
scripts/mint_refresh_token.py  one-time OAuth flow -> Secrets Manager
local_run.py       dry-run either mode locally
tests/             pytest suite (34 tests)
```

## License

MIT. See [LICENSE](LICENSE).
