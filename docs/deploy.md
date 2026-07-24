# Deploy

Prerequisites: [Google setup](google-setup.md) and [AWS setup](aws-setup.md) are done, and the `postmaster/google-oauth` secret exists (the mint script's last step).

## 1. Fill in config.env

```bash
cp config.env.example config.env
```

Edit `config.env`:

| Variable | What it is |
|---|---|
| `DOMAIN` | The sending domain you monitor in Postmaster Tools |
| `SENDER_EMAIL` | SES-verified From address for the emails |
| `RECIPIENT_EMAIL` | Where alerts and recaps go |
| `SES_IDENTITY` | The verified identity `SENDER_EMAIL` belongs to (domain or email) |
| `SPAM_THRESHOLD_PERCENT` | Alert threshold. Google's guidance: stay under 0.1, never exceed 0.3. Default 0.5 keeps noise low. |
| `AWS_REGION` | Deploy region, default `us-east-1` |

## 2. Dry-run locally first

This hits the real Postmaster API with your credentials and prints the emails instead of sending them:

```bash
.venv/bin/python local_run.py --mode daily-check
.venv/bin/python local_run.py --mode weekly-recap
```

You should see your domain's actual daily spam rates. If you get a 403, see the troubleshooting section in [google-setup.md](google-setup.md).

## 3. Deploy

```bash
./deploy.sh
```

The script creates an artifacts bucket in your account, zips `src/`, uploads it, and deploys the `PostmasterNotifier` CloudFormation stack: the Lambda, its IAM role, and two EventBridge schedules (daily check at 13:00 UTC, Monday recap at 12:00 UTC). Rerun the same script to deploy code or config changes.

## 4. Smoke-test

Trigger both modes once by hand. Each sends a real email to `RECIPIENT_EMAIL`:

```bash
aws lambda invoke --function-name postmaster-notifier \
  --payload '{"mode": "weekly-recap"}' --cli-binary-format raw-in-base64-out \
  /dev/stdout --region us-east-1

aws lambda invoke --function-name postmaster-notifier \
  --payload '{"mode": "daily-check"}' --cli-binary-format raw-in-base64-out \
  /dev/stdout --region us-east-1
```

Expected: a JSON result like `{"mode": "daily-check", "new_days": 8, "breaches": 0, ...}` and the emails in your inbox. Note the first daily check evaluates the whole 14-day window, so if any recent day already crossed your threshold you'll get a real alert immediately.

Check logs any time:

```bash
aws logs tail /aws/lambda/postmaster-notifier --since 1h --region us-east-1
```

## What it costs

Lambda: two short invocations a day. EventBridge, SSM, and CloudWatch logs: effectively zero at this volume. Secrets Manager: $0.40/month for the one secret. SES: $0 for this volume. If your AWS account is in the free tier, the whole thing rounds to about $0/month; otherwise pennies.

## Tearing it down

```bash
aws cloudformation delete-stack --stack-name PostmasterNotifier --region us-east-1
aws secretsmanager delete-secret --secret-id postmaster/google-oauth --region us-east-1
```

The artifacts bucket and SSM parameters are cheap to leave, but you can delete those too.
