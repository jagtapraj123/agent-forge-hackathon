# ShadowPM Slack ingest bot

Listens for messages in Slack, files a `Ticket`, and runs the full pipeline (triage → repro → patch → deploy stub).

## Slack app setup

1. Create an app at [api.slack.com/apps](https://api.slack.com/apps)
2. Enable **Socket Mode** → generate an **App-Level Token** (`connections:write`) → `SLACK_APP_TOKEN`
3. **OAuth & Permissions** → Bot Token Scopes:
   - `channels:history`, `groups:history`, `im:history`
   - `chat:write`
4. **Event Subscriptions** → subscribe to `message.channels` (and `message.groups` / `message.im` if needed)
5. Install to workspace → copy **Bot User OAuth Token** → `SLACK_BOT_TOKEN`
6. Invite the bot to your support channel: `/invite @ShadowPM`

## Run

```bash
# Terminal 1 — OrderFlow
cd customer_app && npm run dev

# Terminal 2 — ShadowPM Slack bot
cd shadowpm/services/shared && source .venv/bin/activate
pip install -r ../../apps/ingest-bot/requirements.txt

cd ../../apps/ingest-bot
set -a && source ../../.env && set +a
python -m ingest_bot
```

`shadowpm/.env` needs `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN`. Butterbase is optional.

## Ticket storage

By default tickets persist to **`shadowpm/data/tickets.json`** when `BUTTERBASE_*` is unset. Repro screenshots are PNG files under `shadowpm/data/screenshots/{ticket_id}/` (paths only in JSON). Set both Butterbase vars for cloud persistence. Use `TICKET_STORE=memory` only for ephemeral tests.

## Logs

The bot prints every Slack message and `[ingest]` when a complaint starts the pipeline.

## Where developers see tickets

- **Slack thread** — live updates + final PR/deploy message
- **Butterbase / dashboard** — only when `BUTTERBASE_*` is configured ([apps/web](../web/README.md))
