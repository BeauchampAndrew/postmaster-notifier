#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f config.env ]; then
  echo "config.env not found. Copy config.env.example to config.env and fill in your values." >&2
  exit 1
fi
set -a
# shellcheck disable=SC1091
source config.env
set +a

: "${DOMAIN:?Set DOMAIN in config.env}"
: "${SENDER_EMAIL:?Set SENDER_EMAIL in config.env}"
: "${RECIPIENT_EMAIL:?Set RECIPIENT_EMAIL in config.env}"
: "${SES_IDENTITY:?Set SES_IDENTITY in config.env}"

REGION="${AWS_REGION:-us-east-1}"
STACK=PostmasterNotifier
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="postmaster-notifier-artifacts-$ACCOUNT_ID"
THRESHOLD="${SPAM_THRESHOLD_PERCENT:-0.5}"

# Artifacts bucket (created on first deploy)
if ! aws s3api head-bucket --bucket "$BUCKET" --region "$REGION" 2>/dev/null; then
  aws s3 mb "s3://$BUCKET" --region "$REGION"
  aws s3api put-bucket-tagging --bucket "$BUCKET" --region "$REGION" \
    --tagging 'TagSet=[{Key=Description,Value="PostmasterNotifier - Lambda deploy artifacts"}]'
fi

# Zip src/ flat (handler.py at zip root)
ZIPDIR=$(mktemp -d)
trap 'rm -rf "$ZIPDIR"' EXIT
ZIP="$ZIPDIR/function.zip"
(cd src && zip -qr "$ZIP" . -x "*__pycache__*")

HASH=$(shasum -a 256 "$ZIP" | cut -c1-16)
KEY="lambda/postmaster-notifier-$HASH.zip"
aws s3 cp "$ZIP" "s3://$BUCKET/$KEY" --region "$REGION"

aws cloudformation deploy \
  --stack-name "$STACK" \
  --template-file infra/template.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides \
    "CodeBucket=$BUCKET" \
    "CodeKey=$KEY" \
    "Domain=$DOMAIN" \
    "SenderEmail=$SENDER_EMAIL" \
    "RecipientEmail=$RECIPIENT_EMAIL" \
    "SesIdentity=$SES_IDENTITY" \
    "SpamThresholdPercent=$THRESHOLD" \
  --region "$REGION"

echo "Deployed. Tail logs with:"
echo "  aws logs tail /aws/lambda/postmaster-notifier --follow --since 10m --region $REGION"
