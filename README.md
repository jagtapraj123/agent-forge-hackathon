# agent-forge-hackathon

**AI agents:** see [AGENTS.md](AGENTS.md) for setup, env vars, and run commands.

## Customer app (OrderFlow)

[`customer_app/`](customer_app/) — sales + warehouse order UI.

```bash
cd customer_app && npm install && npm run db:push && npm run dev
```

## ShadowPM (autonomous bug → patch)

| Step | Status |
|------|--------|
| Triage → Repro → Patch | ✅ |
| Pipeline chain | ✅ |
| Slack ingestion | ✅ |
| Deploy (Zeabur) | ⏳ stub — uses `TARGET_STAGING_URL` |
| Dashboard | ✅ `shadowpm/apps/web` — http://localhost:3001 |

### Quick test (no Slack)

```bash
cd shadowpm/services/shared && source .venv/bin/activate
pip install -r ../../apps/ingest-bot/requirements.txt
python ../orchestrator/scripts/run_triage_samples.py
python ../orchestrator/scripts/run_repro_sample.py      # OrderFlow must be running
python ../orchestrator/scripts/run_pipeline_sample.py
```

### Dashboard

```bash
cd shadowpm/apps/web && npm install && npm run dev
```

See [shadowpm/apps/web/README.md](shadowpm/apps/web/README.md). Uses Butterbase credentials from `shadowpm/.env`.

### Slack bot

See [shadowpm/apps/ingest-bot/README.md](shadowpm/apps/ingest-bot/README.md).

Copy `shadowpm/.env.example` → `shadowpm/.env` and set tokens.
