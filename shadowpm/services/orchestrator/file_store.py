"""Persist tickets to shadowpm/data and repro screenshots on disk."""

from __future__ import annotations

import base64
import json
import logging
import re
from pathlib import Path
from uuid import UUID

from schemas import Ticket

logger = logging.getLogger(__name__)

SHADOWPM_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = SHADOWPM_ROOT / "data"
TICKETS_FILE = DATA_DIR / "tickets.json"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"

_DATA_URL_RE = re.compile(r"^data:image/[\w+.-]+;base64,(.+)$", re.DOTALL)


class FileTicketStore:
    """Tickets in data/tickets.json; screenshots as PNG files under data/screenshots/."""

    def __init__(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        TICKETS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        self._tickets: dict[UUID, Ticket] = {}
        self._loaded_mtime: float = 0.0
        self._load()

    def _reload_if_changed(self) -> None:
        if not TICKETS_FILE.exists():
            return
        mtime = TICKETS_FILE.stat().st_mtime
        if mtime > self._loaded_mtime:
            self._load()

    def _load(self) -> None:
        if not TICKETS_FILE.exists():
            return
        try:
            raw = json.loads(TICKETS_FILE.read_text(encoding="utf-8"))
            self._loaded_mtime = TICKETS_FILE.stat().st_mtime
        except json.JSONDecodeError as exc:
            logger.warning("Could not parse %s: %s", TICKETS_FILE, exc)
            return

        rows = raw.get("tickets", raw if isinstance(raw, list) else [])
        migrated = False
        for row in rows:
            ticket = Ticket.model_validate(row)
            if ticket.repro_artifact:
                new_ids, changed = self._migrate_screenshot_refs(
                    ticket.id, ticket.repro_artifact.screenshots
                )
                if changed:
                    ticket.repro_artifact.screenshots = new_ids
                    migrated = True
            self._tickets[ticket.id] = ticket

        if migrated:
            self._persist()
            logger.info("Migrated inline screenshot data URLs to files in %s", SCREENSHOTS_DIR)

    def _migrate_screenshot_refs(
        self, ticket_id: UUID, refs: list[str]
    ) -> tuple[list[str], bool]:
        out: list[str] = []
        changed = False
        for idx, ref in enumerate(refs):
            if ref.startswith("data:"):
                match = _DATA_URL_RE.match(ref)
                if match:
                    png = base64.standard_b64decode(match.group(1))
                    out.append(self.save_screenshot(ticket_id, idx, png))
                    changed = True
                    continue
            out.append(ref)
        return out, changed

    def _persist(self) -> None:
        ordered = sorted(self._tickets.values(), key=lambda t: t.created_at)
        rows = []
        for t in ordered:
            row = t.model_dump(mode="json")
            row.pop("embedding", None)  # keep file small; recompute on triage
            rows.append(row)
        payload = {"tickets": rows}
        TICKETS_FILE.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        self._loaded_mtime = TICKETS_FILE.stat().st_mtime

    def create(self, ticket: Ticket) -> Ticket:
        self._reload_if_changed()
        self._tickets[ticket.id] = ticket.model_copy(deep=True)
        self._persist()
        return ticket

    def get(self, ticket_id: UUID) -> Ticket | None:
        self._reload_if_changed()
        t = self._tickets.get(ticket_id)
        return t.model_copy(deep=True) if t else None

    def save(self, ticket: Ticket) -> Ticket:
        self._reload_if_changed()
        self._tickets[ticket.id] = ticket.model_copy(deep=True)
        self._persist()
        return ticket

    def list_recent(self, limit: int = 50) -> list[Ticket]:
        self._reload_if_changed()
        ordered = sorted(
            self._tickets.values(),
            key=lambda t: t.created_at,
            reverse=True,
        )
        return [t.model_copy(deep=True) for t in ordered[:limit]]

    def save_screenshot(
        self,
        ticket_id: UUID,
        step_index: int,
        content: bytes,
        *,
        content_type: str = "image/png",
    ) -> str:
        if content_type != "image/png":
            logger.warning("Unexpected screenshot type %s, saving as .png", content_type)
        ticket_dir = SCREENSHOTS_DIR / str(ticket_id)
        ticket_dir.mkdir(parents=True, exist_ok=True)
        filename = f"step_{step_index}.png"
        (ticket_dir / filename).write_bytes(content)
        return f"screenshots/{ticket_id}/{filename}"

    @staticmethod
    def screenshot_path(ref: str) -> Path | None:
        """Resolve a stored screenshot ref to an absolute path."""
        if ref.startswith(("http://", "https://", "data:")):
            return None
        path = DATA_DIR / ref
        return path if path.is_file() else None

    @staticmethod
    def screenshot_data_url(ref: str) -> str | None:
        path = FileTicketStore.screenshot_path(ref)
        if path is None:
            return ref if ref.startswith("data:") else None
        b64 = base64.standard_b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
