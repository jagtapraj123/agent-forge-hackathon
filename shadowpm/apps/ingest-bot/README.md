# ShadowPM Slack ingest bot

Listens for messages in Slack, files a `Ticket`, and runs the full pipeline (triage → repro → patch → deploy stub).

## Slack app setup

1. Create an app at [api.slack.com/apps](https://api.slack.com/apps)
2. Enable **Socket Mode** → generate an **App-Level Token** (`connections:write`) → `SLACK_APP_TOKEN`
3. **OAuth & Permissions** → Bot Token Scopes:
   - `channels:history`, `groups:history`, `im:history`
   - `chat:write`
4. Install to workspace → copy **Bot User OAuth Token** → `SLACK_BOT_TOKEN`
5. Invite the bot to your support channel: `/invite @ShadowPM`

## Run

```bash
# Terminal 1 — OrderFlow
cd customer_app && npm run dev

# Terminal 2 — ShadowPM Slack bot
cd shadowpm/services/shared && source .venv/bin/activate
pip install -r ../../apps/ingest-bot/requirements.txt

export SLACK_BOT_TOKEN=xoxb-...
export SLACK_APP_TOKEN=xapp-...
# Optional: only listen in specific channels
export SLACK_CHANNEL_IDS=C01234567

cd ../../apps/ingest-bot
python -m ingest_bot
```

Post a bug report in the channel (10+ characters). The bot replies in the **thread** with pipeline progress and a PR/deploy link when done.

## Where developers see tickets

- **Slack thread** — live updates + final PR/deploy message
- **Butterbase** — if `BUTTERBASE_*` is set in `shadowpm/.env`, tickets persist in the `tickets` table
- **Dashboard** — [apps/web](../web/README.md) on port 3001
