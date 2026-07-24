# Google setup

Three pieces: your domain in Postmaster Tools, an OAuth client that can call the API, and a one-time token mint. Budget 15 minutes.

## 1. Verify your domain in Postmaster Tools

Skip this section if you already see your domain's data at [postmaster.google.com](https://postmaster.google.com).

1. Go to [postmaster.google.com](https://postmaster.google.com) signed in with the Google account you want this system to use.
2. Click **+**, enter your sending domain (the domain in your DKIM signature / `From` address, e.g. `yourdomain.com`).
3. Verify ownership with the TXT record Google gives you, or it may verify instantly if the domain already has DKIM/SPF set up for Google.

Note: Postmaster Tools only shows data for domains that send enough volume to Gmail. Low-volume senders will see gaps or no data. That's a Google limitation, not a setup problem.

## 2. Create a Google Cloud OAuth client and enable the API

The Postmaster API doesn't work with service accounts. You need a normal OAuth client and a refresh token for the account from step 1.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a project (or pick an existing one).
2. **Enable the API:** APIs & Services > Library > search "Gmail Postmaster Tools API" > Enable.
3. **Consent screen** (first time only): APIs & Services > OAuth consent screen. External is fine, fill in the app name and your email, add yourself as a test user. You don't need to publish the app.
4. **Create the client:** APIs & Services > Credentials > Create Credentials > OAuth client ID > Application type **Desktop app**. Download the JSON.
5. Save the JSON into the repo root as `client_secret.json` (it's gitignored), or anywhere you like if you set `GOOGLE_CLIENT_SECRET_PATH` in `config.env`.

## 3. Mint the refresh token

This runs the OAuth consent flow once and stores the resulting credentials in AWS Secrets Manager as `postmaster/google-oauth`. Do [AWS setup](aws-setup.md) first so the CLI has credentials.

```bash
.venv/bin/python scripts/mint_refresh_token.py
```

A browser opens. Log in with the Postmaster Tools account, approve the read-only scope, and you should see `Created secret postmaster/google-oauth` in the terminal.

## Troubleshooting

- **403 SERVICE_DISABLED when running `local_run.py`**: the API isn't enabled on the project that owns your OAuth client. The error includes the exact activation URL. Enable, wait a couple of minutes, retry.
- **403 without SERVICE_DISABLED**: the logged-in account can't see that domain in Postmaster Tools. Check step 1, or have the domain owner add you as a user (Postmaster Tools > domain > Settings > Manage users).
- **No refresh token in response**: the client re-used an old consent. The script forces `prompt=consent`, so this usually means the JSON is a Web client instead of a Desktop client. Recreate as Desktop app.
