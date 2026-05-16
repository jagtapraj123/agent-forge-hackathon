"""AgentField orchestrator — pipeline entrypoints."""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path
from uuid import UUID

_SHARED = Path(__file__).resolve().parents[1] / "shared"
_ORCH = Path(__file__).resolve().parent
sys.path.insert(0, str(_SHARED))
sys.path.insert(0, str(_ORCH))

from agentfield import Agent  # noqa: E402
from config import OrchestratorSettings  # noqa: E402
from memory import TicketMemory  # noqa: E402
from pipeline import run_pipeline  # noqa: E402
from schemas import Ticket  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shadowpm")

agent = Agent(
    node_id="shadowpm-orchestrator",
    agentfield_server=OrchestratorSettings().agentfield_server,
    dev_mode=True,
)


@agent.reasoner()
async def process_ticket(ticket_id: str) -> dict:
    """AgentField: run full pipeline for an existing ticket id."""
    memory = TicketMemory()
    ticket = await memory.get(UUID(ticket_id))
    if ticket is None:
        return {"ok": False, "error": "ticket_not_found"}

    result = await run_pipeline(ticket, memory)
    return {
        "ok": result.status in ("patched", "deployed"),
        "ticket_id": str(result.id),
        "status": result.status,
        "deploy_url": result.deploy_url,
        "pr_url": result.patch.pr_url if result.patch else None,
    }


async def process_new_complaint(ticket: Ticket) -> Ticket:
    """Programmatic entry: new complaint → full pipeline."""
    memory = TicketMemory()
    return await run_pipeline(ticket, memory)


if __name__ == "__main__":
    agent.serve(port=8010)
