#!/usr/bin/env python3
"""Patch agent smoke test — mock reproduced ticket → PR (or compare link)."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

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

from agents.patch import patch_ticket  # noqa: E402
from memory import TicketMemory  # noqa: E402
from repro_samples import ORDERFLOW_CREATE_ORDER_REPRO  # noqa: E402
from schemas import ReproArtifact, Ticket  # noqa: E402


async def main() -> int:
    ticket = Ticket(
        id=uuid4(),
        source="slack",
        raw_text="Create order on /sales never shows success toast after submit",
        author_id="U_PATCH_TEST",
        classification="bug",
        status="reproduced",
        repro_plan=ORDERFLOW_CREATE_ORDER_REPRO,
        repro_artifact=ReproArtifact(
            success=True,
            screenshots=["obj_mock_1"],
            console_errors=["[error] Failed to fetch /api/orders: 500"],
            network_failures=[
                {"method": "POST", "url": "http://localhost:3000/api/orders", "status": 500}
            ],
            failing_selector=".alert-success",
        ),
    )

    memory = TicketMemory()
    print(f"→ Running Patch Agent (store={memory.backend}) …")
    result = await patch_ticket(ticket, memory)

    print(f"  status: {result.status}")
    if result.patch:
        print(f"  branch: {result.patch.branch}")
        print(f"  pr_url: {result.patch.pr_url}")
        print(f"  tests_passed: {result.patch.tests_passed}")
        print(f"  files: {result.patch.files_changed}")
    if result.failure_reason:
        print(f"  failure: {result.failure_reason}")

    if result.status == "patched" and result.patch:
        print("\n✓ Patch smoke passed")
        return 0
    print("\n✗ Patch smoke failed")
    return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
