"""Qoder patch-from-ticket script helpers."""

import importlib.util
import sys
from pathlib import Path
from uuid import uuid4

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_SHARED))
sys.path.insert(0, str(_ORCH))

from schemas import ReproArtifact, Ticket  # noqa: E402

_SCRIPT = _ORCH / "scripts" / "run_qoder_patch_from_ticket.py"
_SPEC = importlib.util.spec_from_file_location("run_qoder_patch_from_ticket", _SCRIPT)
assert _SPEC is not None
script = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(script)


@pytest.mark.asyncio
async def test_select_ticket_picks_newest_patchable_ticket():
    older = Ticket(source="slack", raw_text="older", author_id="u")
    newer = Ticket(
        source="slack",
        raw_text="newer reproduced bug",
        author_id="u",
        classification="bug",
        status="reproduced",
        repro_artifact=ReproArtifact(success=True),
    )

    class Memory:
        async def list_recent(self, limit: int = 100):
            return [older, newer]

        async def get(self, ticket_id):
            return None

    selected = await script._select_ticket(Memory(), None)
    assert selected == newer


@pytest.mark.asyncio
async def test_select_ticket_can_load_specific_id():
    ticket = Ticket(
        id=uuid4(),
        source="slack",
        raw_text="specific reproduced bug",
        author_id="u",
        classification="bug",
        status="reproduced",
        repro_artifact=ReproArtifact(success=True),
    )

    class Memory:
        async def list_recent(self, limit: int = 100):
            return []

        async def get(self, ticket_id):
            return ticket if ticket_id == ticket.id else None

    selected = await script._select_ticket(Memory(), str(ticket.id))
    assert selected == ticket
