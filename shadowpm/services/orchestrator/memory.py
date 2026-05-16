"""Ticket state — Butterbase when configured, else in-process list + JSON file."""

from __future__ import annotations

import base64
import logging
import os
import sys
from pathlib import Path
from typing import Literal, Optional
from uuid import UUID

_SHARED = Path(__file__).resolve().parents[1] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from butterbase import (  # noqa: E402
    ButterbaseClient,
    butterbase_configured,
    row_to_ticket,
    ticket_to_row,
)
from schemas import ReproArtifact, Ticket  # noqa: E402
from ticket_store_file import load_tickets, persist_tickets  # noqa: E402

logger = logging.getLogger(__name__)

Backend = Literal["memory", "butterbase"]

_TICKETS: dict[UUID, Ticket] = {}
_hydrated = False


def _use_memory_backend(explicit: Optional[str] = None) -> bool:
    mode = (explicit or os.environ.get("TICKET_STORE", "")).strip().lower()
    if mode == "memory":
        return True
    if mode == "butterbase":
        return False
    return not butterbase_configured()


def _ensure_hydrated() -> None:
    global _hydrated
    if _hydrated:
        return
    _hydrated = True
    if _TICKETS:
        return
    loaded = load_tickets(from_row=row_to_ticket)
    _TICKETS.update(loaded)
    if loaded:
        logger.info("TicketMemory: loaded %d tickets from file", len(loaded))


def _sync_memory_file() -> None:
    persist_tickets(_TICKETS, to_row=ticket_to_row)


class TicketMemory:
    """Persist and load tickets. Sole mutation surface for agents."""

    def __init__(
        self,
        client: ButterbaseClient | None = None,
        *,
        backend: Optional[Backend] = None,
    ) -> None:
        if client is not None:
            self._backend: Backend = "butterbase"
            self._bb = client
        elif _use_memory_backend(backend):
            self._backend = "memory"
            self._bb = None
            _ensure_hydrated()
            logger.info("TicketMemory: in-memory store (Butterbase not configured)")
        else:
            self._backend = "butterbase"
            self._bb = ButterbaseClient()

    @property
    def backend(self) -> Backend:
        return self._backend

    async def create(self, ticket: Ticket) -> Ticket:
        if self._backend == "memory":
            _ensure_hydrated()
            _TICKETS[ticket.id] = ticket.model_copy(deep=True)
            _sync_memory_file()
            return ticket
        return await self._bb.insert_ticket(ticket)  # type: ignore[union-attr]

    async def get(self, ticket_id: UUID) -> Optional[Ticket]:
        if self._backend == "memory":
            _ensure_hydrated()
            t = _TICKETS.get(ticket_id)
            return t.model_copy(deep=True) if t else None
        return await self._bb.get_ticket(ticket_id)  # type: ignore[union-attr]

    async def save(self, ticket: Ticket) -> Ticket:
        ticket.touch()
        if self._backend == "memory":
            _ensure_hydrated()
            _TICKETS[ticket.id] = ticket.model_copy(deep=True)
            _sync_memory_file()
            return ticket

        fields = ticket_to_row(ticket)
        fields.pop("created_at", None)
        return await self._bb.update_ticket(ticket.id, fields)  # type: ignore[union-attr]

    async def list_recent(self, limit: int = 50) -> list[Ticket]:
        if self._backend == "memory":
            _ensure_hydrated()
            ordered = sorted(
                _TICKETS.values(),
                key=lambda t: t.created_at,
                reverse=True,
            )
            return [t.model_copy(deep=True) for t in ordered[:limit]]
        return await self._bb.list_tickets(limit=limit)  # type: ignore[union-attr]

    async def mark_failed(self, ticket: Ticket, reason: str) -> Ticket:
        ticket.status = "failed"
        ticket.failure_reason = reason
        return await self.save(ticket)

    async def store_repro_screenshot(
        self,
        ticket_id: UUID,
        *,
        step_index: int,
        content: bytes,
        content_type: str = "image/png",
    ) -> str:
        if self._backend == "memory":
            b64 = base64.standard_b64encode(content).decode("ascii")
            return f"data:{content_type};base64,{b64}"

        filename = f"repro/{ticket_id}/step_{step_index}.png"
        return await self._bb.upload_bytes(  # type: ignore[union-attr]
            filename=filename,
            content=content,
            content_type=content_type,
            public=True,
        )

    async def resolve_artifact_urls(self, artifact: ReproArtifact) -> list[str]:
        urls: list[str] = []
        for object_id in artifact.screenshots:
            if object_id.startswith(("http://", "https://", "data:")):
                urls.append(object_id)
            elif self._backend == "memory":
                urls.append(object_id)
            else:
                urls.append(
                    await self._bb.get_download_url(object_id)  # type: ignore[union-attr]
                )
        return urls
