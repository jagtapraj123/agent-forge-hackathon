"""Ticket state — local file store only."""

from __future__ import annotations

import base64
import logging
import sys
from pathlib import Path
from typing import Literal, Optional
from uuid import UUID

_SHARED = Path(__file__).resolve().parents[1] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from file_store import DATA_DIR, FileTicketStore  # noqa: E402
from schemas import ReproArtifact, Ticket  # noqa: E402

logger = logging.getLogger(__name__)

Backend = Literal["memory", "file"]

_TICKETS: dict[UUID, Ticket] = {}


def _resolve_backend(explicit: Optional[str] = None) -> Backend:
    return "file"


class TicketMemory:
    """Persist and load tickets. Sole mutation surface for agents."""

    def __init__(
        self,
        client: object | None = None,
        *,
        backend: Optional[Backend] = None,
    ) -> None:
        if client is not None:
            logger.info("TicketMemory: ignoring Butterbase client; local file store is forced")
        self._backend = _resolve_backend(backend)
        self._file = FileTicketStore()
        logger.info("TicketMemory: file store at %s", DATA_DIR)

    @property
    def backend(self) -> Backend:
        return self._backend

    async def create(self, ticket: Ticket) -> Ticket:
        if self._backend == "memory":
            _TICKETS[ticket.id] = ticket.model_copy(deep=True)
            return ticket
        if self._backend == "file":
            return self._file.create(ticket)  # type: ignore[union-attr]
        raise RuntimeError(f"Unsupported ticket backend: {self._backend}")

    async def get(self, ticket_id: UUID) -> Optional[Ticket]:
        if self._backend == "memory":
            t = _TICKETS.get(ticket_id)
            return t.model_copy(deep=True) if t else None
        if self._backend == "file":
            return self._file.get(ticket_id)  # type: ignore[union-attr]
        raise RuntimeError(f"Unsupported ticket backend: {self._backend}")

    async def save(self, ticket: Ticket) -> Ticket:
        ticket.touch()
        if self._backend == "memory":
            _TICKETS[ticket.id] = ticket.model_copy(deep=True)
            return ticket
        if self._backend == "file":
            return self._file.save(ticket)  # type: ignore[union-attr]
        raise RuntimeError(f"Unsupported ticket backend: {self._backend}")

    async def list_recent(self, limit: int = 50) -> list[Ticket]:
        if self._backend == "memory":
            ordered = sorted(
                _TICKETS.values(),
                key=lambda t: t.created_at,
                reverse=True,
            )
            return [t.model_copy(deep=True) for t in ordered[:limit]]
        if self._backend == "file":
            return self._file.list_recent(limit)  # type: ignore[union-attr]
        raise RuntimeError(f"Unsupported ticket backend: {self._backend}")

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
        if self._backend == "file":
            return self._file.save_screenshot(  # type: ignore[union-attr]
                ticket_id,
                step_index,
                content,
                content_type=content_type,
            )

        if self._backend == "memory":
            b64 = base64.standard_b64encode(content).decode("ascii")
            return f"data:{content_type};base64,{b64}"

        raise RuntimeError(f"Unsupported ticket backend: {self._backend}")

    async def resolve_artifact_urls(self, artifact: ReproArtifact) -> list[str]:
        urls: list[str] = []
        for object_id in artifact.screenshots:
            if object_id.startswith(("http://", "https://", "data:")):
                urls.append(object_id)
            elif self._backend == "file":
                data_url = FileTicketStore.screenshot_data_url(object_id)
                urls.append(data_url or object_id)
            elif self._backend == "memory":
                urls.append(object_id)
            else:
                urls.append(object_id)
        return urls
