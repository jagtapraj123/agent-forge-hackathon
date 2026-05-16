"""TicketMemory tests for forced local file storage."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_SHARED))
sys.path.insert(0, str(_ORCH))

import file_store  # noqa: E402
from memory import TicketMemory  # noqa: E402
from schemas import Ticket  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_file_store(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setattr(file_store, "DATA_DIR", data)
    monkeypatch.setattr(file_store, "TICKETS_FILE", tmp_path / "tickets.json")
    monkeypatch.setattr(file_store, "SCREENSHOTS_DIR", data / "screenshots")


@pytest.mark.asyncio
async def test_butterbase_client_is_ignored():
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

    mock_bb.update_ticket.assert_not_awaited()
    assert memory.backend == "file"
    assert file_store.TICKETS_FILE.exists()
    assert result.status == "triaged"


@pytest.mark.asyncio
async def test_file_backend_even_when_butterbase_is_set(monkeypatch):
    monkeypatch.setenv("BUTTERBASE_PROJECT_ID", "project")
    monkeypatch.setenv("BUTTERBASE_API_KEY", "bb_sk_secret")
    monkeypatch.delenv("TICKET_STORE", raising=False)

    memory = TicketMemory()
    assert memory.backend == "file"


@pytest.mark.asyncio
async def test_file_backend_even_when_memory_requested(monkeypatch):
    monkeypatch.delenv("BUTTERBASE_PROJECT_ID", raising=False)
    monkeypatch.delenv("BUTTERBASE_API_KEY", raising=False)
    monkeypatch.setenv("TICKET_STORE", "memory")

    memory = TicketMemory()
    assert memory.backend == "file"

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
