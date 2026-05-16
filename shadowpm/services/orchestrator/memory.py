"""Ticket state + Butterbase — all agent mutations go through this module."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional
from uuid import UUID

# Shared package path (editable install preferred in production)
_SHARED = Path(__file__).resolve().parents[1] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from butterbase import (  # noqa: E402
    ButterbaseClient,
    ticket_to_row,
)
from schemas import ReproArtifact, Ticket  # noqa: E402


class TicketMemory:
    """Persist and load tickets via Butterbase. Sole mutation surface for agents."""

    def __init__(self, client: ButterbaseClient | None = None) -> None:
        self._bb = client or ButterbaseClient()

    async def create(self, ticket: Ticket) -> Ticket:
        """Insert a new ticket (ingestion → pipeline entry)."""
        return await self._bb.insert_ticket(ticket)

    async def get(self, ticket_id: UUID) -> Optional[Ticket]:
        return await self._bb.get_ticket(ticket_id)

    async def save(self, ticket: Ticket) -> Ticket:
        """Upsert ticket state after an agent stage completes."""
        ticket.touch()
        fields = ticket_to_row(ticket)
        # id + created_at are immutable on update
        fields.pop("created_at", None)
        return await self._bb.update_ticket(ticket.id, fields)

    async def list_recent(self, limit: int = 50) -> list[Ticket]:
        """Last N tickets — Triage Agent dedupe embedding similarity."""
        return await self._bb.list_tickets(limit=limit)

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
        """Upload screenshot to Butterbase storage; returns objectId."""
        filename = f"repro/{ticket_id}/step_{step_index}.png"
        return await self._bb.upload_bytes(
            filename=filename,
            content=content,
            content_type=content_type,
            public=True,
        )

    async def resolve_artifact_urls(
        self, artifact: ReproArtifact
    ) -> list[str]:
        """Resolve storage objectIds → presigned download URLs for PR/dashboard."""
        urls: list[str] = []
        for object_id in artifact.screenshots:
            if object_id.startswith("http"):
                urls.append(object_id)
            else:
                urls.append(await self._bb.get_download_url(object_id))
        return urls
