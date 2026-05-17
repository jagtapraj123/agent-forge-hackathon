#!/usr/bin/env python3
"""Run only the Qoder patch stage using a ticket from shadowpm/data/tickets.json."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path
from uuid import UUID

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
_SHADOWPM = _ORCH.parents[1]
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

_env = _SHADOWPM / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

from agents.patch import patch_ticket  # noqa: E402
from file_store import TICKETS_FILE  # noqa: E402
from memory import TicketMemory  # noqa: E402
from schemas import Ticket  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Load a reproduced ticket from shadowpm/data/tickets.json "
            "and run only the Qoder patch stage. This skips Slack ingestion and live repro."
        )
    )
    parser.add_argument(
        "--ticket-id",
        help="Specific ticket UUID to patch. Defaults to the newest ticket that can patch.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List patchable tickets and exit without running Qoder.",
    )
    return parser.parse_args()


async def _select_ticket(
    memory: TicketMemory, ticket_id: str | None
) -> Ticket | None:
    if ticket_id:
        return await memory.get(UUID(ticket_id))

    for ticket in await memory.list_recent(limit=100):
        if ticket.can_patch():
            return ticket
    return None


def _describe_ticket(ticket: Ticket) -> str:
    summary = ticket.raw_text.replace("\n", " ")[:90]
    return (
        f"{ticket.id} status={ticket.status} "
        f"classification={ticket.classification} can_patch={ticket.can_patch()} "
        f"summary={summary!r}"
    )


async def main() -> int:
    args = _parse_args()
    memory = TicketMemory()
    tickets = await memory.list_recent(limit=100)

    print(f"Ticket file: {TICKETS_FILE}")
    print(f"Loaded tickets: {len(tickets)}")

    patchable = [ticket for ticket in tickets if ticket.can_patch()]
    if args.list:
        print("\nPatchable tickets:")
        for ticket in patchable:
            print(f"  {_describe_ticket(ticket)}")
        return 0

    ticket = await _select_ticket(memory, args.ticket_id)
    if ticket is None:
        print(
            "\nNo patchable ticket found. Use --list to inspect tickets or pass "
            "--ticket-id for a reproduced ticket."
        )
        return 1

    if not ticket.can_patch():
        print(f"\nTicket is not patchable: {_describe_ticket(ticket)}")
        print("Expected a successful repro_artifact and no existing patch.")
        return 1

    print(f"\nRunning Qoder patch stage for:\n  {_describe_ticket(ticket)}")
    print(
        "This will let Qoder edit customer_app/ in place on your current branch, "
        "run the build, and record a PR/compare URL.\n"
    )

    result = await patch_ticket(ticket, memory)
    print(f"Final status: {result.status}")
    if result.failure_reason:
        print(f"Failure: {result.failure_reason}")
    if result.patch:
        print(f"Branch: {result.patch.branch}")
        print(f"PR/compare URL: {result.patch.pr_url}")
        print(f"Tests passed: {result.patch.tests_passed}")
        print(f"Files changed: {', '.join(result.patch.files_changed)}")

    return 0 if result.status == "patched" else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
