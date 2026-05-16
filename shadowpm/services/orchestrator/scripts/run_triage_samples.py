#!/usr/bin/env python3
"""Run triage on 10 hardcoded sample complaints and print results."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Paths: orchestrator + shared
_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
_ROOT = _ORCH.parents[1]
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

# Load shadowpm/.env
_env = _ROOT / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

from agents.triage import triage_ticket  # noqa: E402
from llm import TokenRouterClient  # noqa: E402
from memory import TicketMemory  # noqa: E402
from samples import SAMPLE_COMPLAINTS, sample_to_ticket  # noqa: E402


class InMemoryMemory(TicketMemory):
    """TicketMemory backed by an in-memory store (no Butterbase required)."""

    def __init__(self) -> None:
        super().__init__(client=MagicMock())
        self._store: dict = {}

    async def create(self, ticket):
        self._store[ticket.id] = ticket.model_copy(deep=True)
        return ticket

    async def get(self, ticket_id):
        t = self._store.get(ticket_id)
        return t.model_copy(deep=True) if t else None

    async def save(self, ticket):
        self._store[ticket.id] = ticket.model_copy(deep=True)
        return ticket

    async def list_recent(self, limit: int = 50):
        tickets = sorted(
            self._store.values(),
            key=lambda t: t.created_at,
            reverse=True,
        )
        return [t.model_copy(deep=True) for t in tickets[:limit]]


async def main() -> int:
    llm = TokenRouterClient()
    mode = "live (TokenRouter glm-5.1)" if llm.configured else "mock (offline heuristics)"
    print(f"ShadowPM Triage — {mode}\n")

    memory = InMemoryMemory()
    passed = 0
    failed = 0

    for sample in SAMPLE_COMPLAINTS:
        ticket = sample_to_ticket(sample)
        result = await triage_ticket(ticket, memory, llm=llm, persist=True)

        if sample.expected in ("noise", "feature"):
            ok = result is not None and result.status == "failed"
            label = result.classification if result else "—"
        else:
            ok = (
                result is not None
                and result.classification == "bug"
                and result.status == "triaged"
                and result.repro_plan is not None
            )
            label = result.status if result else "—"

        icon = "✓" if ok else "✗"
        if ok:
            passed += 1
        else:
            failed += 1

        print(f"{icon} [{sample.id}] expected={sample.expected} got={label}")
        if not ok and result:
            print(f"    reason: {result.failure_reason}")
        elif ok and result and result.repro_plan:
            print(f"    steps: {len(result.repro_plan.steps)} | {result.repro_plan.expected_failure[:60]}…")

    print(f"\n{passed}/{len(SAMPLE_COMPLAINTS)} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
