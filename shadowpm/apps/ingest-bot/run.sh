#!/usr/bin/env bash
# Start Slack ingest bot with venv + shadowpm/.env
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT/services/shared"
source .venv/bin/activate
pip install -q -r "$ROOT/apps/ingest-bot/requirements.txt"
cd "$ROOT/apps/ingest-bot"
set -a
source "$ROOT/.env"
set +a
exec python -m ingest_bot
