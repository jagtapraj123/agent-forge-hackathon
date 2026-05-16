# Agent guide: ShadowPM + OrderFlow

This file is for AI coding agents operating in this repository. Follow it for setup, run commands, and architectural constraints.

## What this repo is

| Path | Role |
|------|------|
| `customer_app/` | **OrderFlow** — Next.js 15 target app (bugs are reproduced and patched here) |
| `shadowpm/services/shared/` | Pydantic schemas, `llm.py` (TokenRouter), `butterbase.py` |
| `shadowpm/services/orchestrator/` | Pipeline agents: triage → repro → patch → deploy (stub) |
| `shadowpm/apps/ingest-bot/` | Slack Socket Mode bot → `run_pipeline()` |
| `shadowpm/apps/web/` | Next.js 14 dashboard (port **3001**) |
| `shadowpm/.env` | **Local secrets** (gitignored). Copy from `shadowpm/.env.example` |

**Pipeline flow:** Slack message → `Ticket` → triage → Playwright repro on OrderFlow → patch + `npm run build` → GitHub PR (or compare URL) → deploy stub sets `TARGET_STAGING_URL`.

## Prerequisites

- **Node.js 18+** and npm (OrderFlow + dashboard)
- **Python 3.11+** (orchestrator)
- **Playwright Chromium** (repro agent)
- Optional API keys: Slack, TokenRouter, GitHub, Butterbase, Actionbook

## One-time setup

### 1. OrderFlow (customer app)

```bash
cd customer_app
npm install
npm run db:push
```

### 2. Python venv (orchestrator + Slack bot)

```bash
cd shadowpm/services/shared
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
pip install -r ../../apps/ingest-bot/requirements.txt
playwright install chromium
```

### 3. Environment file

```bash
cp shadowpm/.env.example shadowpm/.env
```

Edit `shadowpm/.env`. Minimum for **local pipeline without Slack**:

```env
TARGET_STAGING_URL=http://localhost:3000
CUSTOMER_APP_PATH=customer_app
```

Minimum for **Slack ingestion**:

```env
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
TARGET_STAGING_URL=http://localhost:3000
```

Leave `BUTTERBASE_*` empty to use **in-memory tickets** (default). Set both Butterbase vars to persist tickets and power the dashboard.

### 4. Dashboard (optional)

```bash
cd shadowpm/apps/web
npm install
```

`next.config.mjs` loads `shadowpm/.env` automatically.

## How to run (typical dev session)

Use **three terminals** for full Slack + repro flow.

### Terminal A — OrderFlow (required for repro)

```bash
cd customer_app
npm run dev
```

Serves **http://localhost:3000**.

### Terminal B — Slack ingest bot (optional)

```bash
cd shadowpm/services/shared
source .venv/bin/activate
cd ../../apps/ingest-bot
set -a && source ../../.env && set +a
python -m ingest_bot
```

Expect logs:

- `Ticket store: memory` (or `butterbase`)
- `Bolt app is running!`
- `[slack] message …` for every message
- `[ingest] starting pipeline …` when a complaint is accepted (≥ 10 characters)

**Slack app requirements:** Socket Mode, bot scopes `channels:history`, `groups:history`, `im:history`, `chat:write`, bot events `message.channels` (and `message.groups` / `message.im` if needed). Invite bot: `/invite @YourBot`.

**macOS SSL:** If Slack connection fails with certificate errors, `certifi` is applied automatically in `slack_bot.py` on startup.

### Terminal C — Dashboard (optional)

```bash
cd shadowpm/apps/web
npm run dev
```

Open **http://localhost:3001**. Empty board without Butterbase; with Butterbase, shows tickets + realtime kanban.

## Smoke tests (no Slack)

From `shadowpm/services/shared` with venv active and OrderFlow on :3000:

```bash
python ../orchestrator/scripts/run_triage_samples.py
python ../orchestrator/scripts/run_repro_sample.py
python ../orchestrator/scripts/run_patch_sample.py
python ../orchestrator/scripts/run_pipeline_sample.py
```

Run unit tests:

```bash
cd shadowpm/services/shared && python -m pytest -q
cd shadowpm/services/orchestrator && python -m pytest -q
```

## Environment variables reference

| Variable | Required | Purpose |
|----------|----------|---------|
| `TARGET_STAGING_URL` | Yes (repro) | OrderFlow URL, default `http://localhost:3000` |
| `CUSTOMER_APP_PATH` | No | Path to `customer_app/`, default `customer_app` |
| `TARGET_REPO_URL` | No | GitHub repo for PRs |
| `SLACK_BOT_TOKEN` | Slack only | Bot OAuth token (`xoxb-`) |
| `SLACK_APP_TOKEN` | Slack only | App-level token (`xapp-`, Socket Mode) |
| `SLACK_CHANNEL_IDS` | No | Comma-separated channel IDs; empty = all channels bot is in |
| `TOKENROUTER_API_KEY` | No | Live triage (GLM-5.1) and patch (Qwen3-Coder); else mocks |
| `GITHUB_TOKEN` | No | Real PR creation; else GitHub compare URL |
| `BUTTERBASE_PROJECT_ID` | No | Persist tickets + dashboard |
| `BUTTERBASE_API_KEY` | No | Butterbase service key (`bb_sk_`) |
| `TICKET_STORE` | No | `memory` forces in-memory; `butterbase` forces Butterbase |
| `ACTIONBOOK_API_KEY` | No | Selector resolution; plans include CSS selectors for OrderFlow |
| `ZEABUR_*` | No | **Not implemented** — deploy agent is a stub |

## Architecture rules (do not violate)

1. **All LLM calls** go through `shadowpm/services/shared/llm.py` (TokenRouter).
2. **All ticket mutations** go through `shadowpm/services/orchestrator/memory.py` (`TicketMemory`).
3. **No patch without successful repro** — enforced in `schemas.py` (`patch` requires `repro_artifact.success`).
4. **Max 2 repro attempts** then `status=failed`.
5. **PR body** must include screenshot evidence, console errors, repro steps (see `github_client.build_pr_body`).
6. Patch commits must use **`git_commit_paths`** (only changed files), never `git add -A`.

## Ticket storage

| Mode | When | Notes |
|------|------|-------|
| **memory** | `BUTTERBASE_*` unset or `TICKET_STORE=memory` | In-process dict + `shadowpm/data/tickets.json`; **dashboard reads the same file** (polls every 3s); screenshots as `data:` URLs |
| **butterbase** | Both `BUTTERBASE_PROJECT_ID` and `BUTTERBASE_API_KEY` set | Dashboard + persistence; apply `shadowpm/infra/butterbase/schema.json`; Butterbase realtime WebSocket |

## What is implemented vs stub

| Component | Status |
|-----------|--------|
| Triage (mock + TokenRouter) | ✅ |
| Repro (Playwright + OrderFlow plans) | ✅ |
| Patch (Expert Panel mock + real git/build/PR) | ✅ |
| Deploy (Zeabur) | ⏳ Stub — sets `deploy_url` to `TARGET_STAGING_URL` |
| Slack ingest | ✅ |
| Discord ingest | ❌ Schema only |
| Dashboard | ✅ (needs Butterbase for data) |
| AgentField `agent.serve()` | ✅ `main.py` port 8010; observability iframe optional |

## Repo layout (orchestrator)

```
shadowpm/services/orchestrator/
├── pipeline.py          # run_pipeline()
├── memory.py            # TicketMemory (memory | butterbase)
├── agents/
│   ├── triage.py
│   ├── repro.py
│   ├── patch.py
│   └── deploy.py        # stub
├── repro_runner.py      # Playwright
├── actionbook_client.py
├── github_client.py
├── qoder_client.py
└── scripts/             # smoke tests
```

## Common failures

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: slack_bolt` | `pip install -r shadowpm/apps/ingest-bot/requirements.txt` in venv |
| Playwright browser missing | `playwright install chromium` in venv |
| Repro hangs / fails | Start OrderFlow on `TARGET_STAGING_URL` |
| `BUTTERBASE_* must be set` | Unset keys or set `TICKET_STORE=memory` |
| Slack SSL error (macOS) | Restart bot; certifi wired in `slack_bot._load_env()` |
| Patch fails build | Fix `customer_app` TypeScript/build errors |
| Bot ignores messages | Message &lt; 10 chars; bot not in channel; wrong `SLACK_CHANNEL_IDS` |

## Git / secrets

- Never commit `shadowpm/.env`, `node_modules/`, `.venv/`, `.playwright-browsers/`.
- `.gitignore` at repo root covers runtime artifacts.
- Use `shadowpm/.env.example` with placeholders only.

## Quick reference: ports

| Service | URL |
|---------|-----|
| OrderFlow | http://localhost:3000 |
| ShadowPM dashboard | http://localhost:3001 |
| AgentField (optional) | http://localhost:8080 |
| Orchestrator `agent.serve()` | http://localhost:8010 |
