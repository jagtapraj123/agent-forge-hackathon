"""Shared JSON file for in-memory tickets (dashboard reads the same file)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from uuid import UUID

logger = logging.getLogger(__name__)

# shadowpm/data/tickets.json
_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
TICKETS_FILE = _DATA_DIR / "tickets.json"


def persist_tickets(tickets: dict[UUID, object], *, to_row) -> None:
    """Write tickets dict to JSON (rows via ticket_to_row)."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for ticket in tickets.values():
        row = to_row(ticket)
        row.pop("embedding", None)
        rows.append(row)
    rows.sort(key=lambda r: r.get("updated_at", ""), reverse=True)
    TICKETS_FILE.write_text(
        json.dumps({"tickets": rows, "store": "memory"}, indent=2),
        encoding="utf-8",
    )
    logger.debug("Wrote %d tickets to %s", len(rows), TICKETS_FILE)


def load_tickets(*, from_row) -> dict[UUID, object]:
    """Load tickets from JSON file into dict keyed by id."""
    if not TICKETS_FILE.exists():
        return {}
    try:
        data = json.loads(TICKETS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read %s: %s", TICKETS_FILE, exc)
        return {}
    out: dict[UUID, object] = {}
    for row in data.get("tickets", []):
        try:
            ticket = from_row(row)
            out[ticket.id] = ticket
        except Exception as exc:
            logger.warning("Skipping invalid ticket row: %s", exc)
    return out
