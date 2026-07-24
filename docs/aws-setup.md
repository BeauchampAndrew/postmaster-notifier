# AWS setup

Two pieces: CLI credentials so the deploy script can create the stack, and a verified SES sender so the Lambda can email you. Budget 10 minutes plus SES verification wait.

## 1. CLI credentials

Install the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) and configure it:

```bash
aws configure
```

Use an IAM user or SSO profile that can create CloudFormation stacks, IAM roles, Lambda functions, EventBridge rules, S3 buckets, Secrets Manager secrets, and SSM parameters. Admin access on a personal account is the simple path; if you scope it down, those are the services involved.

Check it works:

```bash
aws sts get-caller-identity
```

## 2. Verify an SES sender

The Lambda sends email through SES, which only sends from verified identities.

**Verify a domain (recommended):** SES console > Identities > Create identity > Domain. Add the DKIM CNAME records SES gives you to your DNS. Once verified, any address at that domain can send, so `alerts@yourdomain.com` works without its own verification.

**Or verify a single email address:** Create identity > Email address, click the confirmation link SES sends you. Faster, but then `SES_IDENTITY` in `config.env` must be that exact address.

## 3. The SES sandbox

New SES accounts start in sandbox mode: you can only send **to** verified addresses. Two ways to handle it:

- **Stay in the sandbox** (fine for this project): also verify your recipient address as an identity. You're only emailing yourself.
- **Request production access**: SES console > Account dashboard > Request production access. Takes about a day. Needed only if you want to send to addresses you haven't verified.

## 4. Region

Everything deploys to one region, `us-east-1` by default (set `AWS_REGION` in `config.env` to change it). Your SES identity must be verified in the same region the stack deploys to.
