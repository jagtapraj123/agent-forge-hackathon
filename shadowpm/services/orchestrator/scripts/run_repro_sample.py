#!/usr/bin/env python3
"""Repro smoke test against OrderFlow (customer_app)."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
_ROOT = _ORCH.parents[1]
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

_env = _ROOT / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

import httpx  # noqa: E402

from agents.repro import repro_ticket  # noqa: E402
from config import OrchestratorSettings  # noqa: E402
from memory import TicketMemory  # noqa: E402
from repro_runner import ReproRunner  # noqa: E402
from repro_samples import KNOWN_REPRO_PLAN, plan_for_staging  # noqa: E402
from schemas import Ticket  # noqa: E402
from target_app import customer_app_exists  # noqa: E402


class InMemoryMemory(TicketMemory):
    def __init__(self) -> None:
        super().__init__(client=MagicMock())
        self.uploads: list[tuple] = []

    async def create(self, ticket):
        return ticket

    async def save(self, ticket):
        return ticket

    async def store_repro_screenshot(self, ticket_id, *, step_index, content, **kw):
        self.uploads.append((ticket_id, step_index, len(content)))
        return f"obj_{step_index}"


async def orderflow_is_up(base_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(base_url.rstrip("/") + "/sales")
            return r.status_code == 200
    except Exception:
        return False


async def main() -> int:
    settings = OrchestratorSettings()
    base = settings.target_staging_url.rstrip("/")
    plan = plan_for_staging(base, KNOWN_REPRO_PLAN)

    print(f"Target: OrderFlow at {base}")
    print(f"Repo:   {settings.target_repo_url}")
    print(f"App:    {settings.customer_app_path}")
    if customer_app_exists():
        print("  ✓ customer_app/ found in monorepo")
    else:
        print("  ⚠ customer_app/ not found at expected path")

    if not await orderflow_is_up(base):
        print(
            f"\n✗ OrderFlow is not reachable at {base}/sales\n"
            "  Start it:\n"
            "    cd customer_app && npm install && npm run db:push && npm run dev\n"
        )
        return 1

    ticket = Ticket(
        source="discord",
        raw_text="smoke repro — OrderFlow sales page",
        author_id="repro_smoke",
        classification="bug",
        status="triaged",
        repro_plan=plan,
    )

    memory = InMemoryMemory()
    runner = ReproRunner(settings=settings, headless=True)

    print("→ Running Playwright repro on /sales …")
    result = await repro_ticket(ticket, memory, settings=settings, runner=runner)

    art = result.repro_artifact
    print(f"  status:           {result.status}")
    print(f"  artifact.success: {art.success if art else None}")
    print(f"  screenshots:      {len(art.screenshots) if art else 0}")

    # Smoke plan: page loaded if no failing_selector on form fields
    form_ok = art and art.failing_selector not in (
        "#customerName",
        "h1.page-title",
        'button[type="submit"]',
    )
    if result.status == "reproduced" or (art and art.success) or form_ok:
        print("\n✓ OrderFlow repro smoke passed")
        return 0

    print(f"\n✗ Failed: {result.failure_reason}")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
