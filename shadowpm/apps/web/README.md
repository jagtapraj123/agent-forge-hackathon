# ShadowPM Dashboard

Next.js 14 dashboard for the hackathon pipeline.

## Routes

- `/` — Live kanban (new → triaged → reproduced → patched → deployed + failed lane)
- `/tickets/[id]` — Complaint, repro screenshots, PR diff, deploy URL
- `/agents` — AgentField iframe embed

## Setup

```bash
cd shadowpm/apps/web
cp .env.local.example .env.local
# Add Butterbase credentials (same as shadowpm/.env)
npm install
npm run dev
```

Open http://localhost:3001 (OrderFlow stays on :3000).

**Without Butterbase:** reads `shadowpm/data/tickets.json` (written by the Slack bot / pipeline) and polls every 3s.

**With Butterbase:** realtime WebSocket via `/api/realtime-config`.
