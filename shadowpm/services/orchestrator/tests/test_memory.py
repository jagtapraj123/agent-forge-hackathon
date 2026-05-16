"""TicketMemory tests with mocked Butterbase client."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_SHARED))
sys.path.insert(0, str(_ORCH))

from memory import TicketMemory  # noqa: E402
from schemas import Ticket  # noqa: E402


@pytest.mark.asyncio
async def test_save_calls_update():
    mock_bb = MagicMock()
    ticket_id = uuid4()
    ticket = Ticket(
        id=ticket_id,
        source="discord",
        raw_text="bug",
        author_id="a1",
        status="triaged",
    )
    mock_bb.update_ticket = AsyncMock(return_value=ticket)

    memory = TicketMemory(client=mock_bb)
    result = await memory.save(ticket)

    mock_bb.update_ticket.assert_awaited_once()
    call_args = mock_bb.update_ticket.await_args
    assert call_args[0][0] == ticket_id
    assert "updated_at" in call_args[0][1]
    assert result.status == "triaged"


@pytest.mark.asyncio
async def test_memory_persists_to_json_file(monkeypatch, tmp_path):
    monkeypatch.setenv("TICKET_STORE", "memory")
    tickets_file = tmp_path / "tickets.json"

    import memory as memory_mod
    import ticket_store_file as tsf

    monkeypatch.setattr(tsf, "TICKETS_FILE", tickets_file)
    memory_mod._TICKETS.clear()
    memory_mod._hydrated = False

    memory = TicketMemory()
    ticket = Ticket(source="slack", raw_text="checkout broken", author_id="u1")
    await memory.create(ticket)

    assert tickets_file.exists()
    memory_mod._TICKETS.clear()
    memory_mod._hydrated = False
    memory2 = TicketMemory()
    loaded = await memory2.get(ticket.id)
    assert loaded is not None
    assert loaded.raw_text == "checkout broken"


@pytest.mark.asyncio
async def test_in_memory_backend_when_butterbase_unset(monkeypatch):
    monkeypatch.delenv("BUTTERBASE_PROJECT_ID", raising=False)
    monkeypatch.delenv("BUTTERBASE_API_KEY", raising=False)
    monkeypatch.setenv("TICKET_STORE", "memory")

    memory = TicketMemory()
    assert memory.backend == "memory"

    ticket = Ticket(source="slack", raw_text="button broken", author_id="u1")
    await memory.create(ticket)
    loaded = await memory.get(ticket.id)
    assert loaded is not None
    assert loaded.raw_text == "button broken"


@pytest.mark.asyncio
async def test_mark_failed():
    mock_bb = MagicMock()
    ticket = Ticket(source="forum", raw_text="x", author_id="u")
    mock_bb.update_ticket = AsyncMock(return_value=ticket)

    memory = TicketMemory(client=mock_bb)
    await memory.mark_failed(ticket, "Could not reproduce")

    assert ticket.status == "failed"
    assert ticket.failure_reason == "Could not reproduce"
