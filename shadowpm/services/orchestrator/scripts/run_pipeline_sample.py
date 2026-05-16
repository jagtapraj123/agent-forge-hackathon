#!/usr/bin/env python3
"""Run full pipeline on one OrderFlow complaint (no Slack)."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
_ROOT = _ORCH.parents[2]
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

_env = _ROOT / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

from memory import TicketMemory  # noqa: E402
from pipeline import run_pipeline  # noqa: E402
from schemas import Ticket  # noqa: E402


class InMemoryMemory(TicketMemory):
    def __init__(self):
        super().__init__(client=MagicMock())
        self._tickets = {}

    async def create(self, ticket):
        self._tickets[ticket.id] = ticket.model_copy(deep=True)
        return ticket

    async def get(self, ticket_id):
        t = self._tickets.get(ticket_id)
        return t.model_copy(deep=True) if t else None

    async def save(self, ticket):
        self._tickets[ticket.id] = ticket.model_copy(deep=True)
        return ticket

    async def list_recent(self, limit=50):
        return list(self._tickets.values())[-limit:]

    async def store_repro_screenshot(self, ticket_id, *, step_index, content, **kw):
        return f"obj_{step_index}"


async def main() -> int:
    ticket = Ticket(
        source="slack",
        raw_text=(
            "On OrderFlow /sales, clicking Create order does nothing — "
            "no success message after filling the form."
        ),
        author_id="pipeline_test",
    )

    memory = InMemoryMemory()
    print("→ Full pipeline (triage → repro → patch → deploy stub)\n")

    async def print_notify(msg: str) -> None:
        print(f"  {msg}")

    result = await run_pipeline(ticket, memory, notify=print_notify)

    print(f"\nFinal status: {result.status}")
    if result.patch:
        print(f"PR: {result.patch.pr_url}")
    if result.deploy_url:
        print(f"Deploy: {result.deploy_url}")
    return 0 if result.status == "deployed" else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
