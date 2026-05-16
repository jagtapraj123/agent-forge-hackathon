"""Deploy Agent — stub (Zeabur deferred). Posts deploy URL to source thread."""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import UUID

_SHARED = Path(__file__).resolve().parents[2] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from agentfield import Agent  # noqa: E402
from config import OrchestratorSettings  # noqa: E402
from memory import TicketMemory  # noqa: E402
from schemas import Ticket  # noqa: E402

agent = Agent(
    node_id="shadowpm-deploy",
    agentfield_server=OrchestratorSettings().agentfield_server,
    dev_mode=True,
)


async def deploy_ticket(
    ticket: Ticket,
    memory: TicketMemory,
    *,
    settings: OrchestratorSettings | None = None,
) -> Ticket:
    """
    Stub deploy: treat TARGET_STAGING_URL as the live app (local or Zeabur later).

    Zeabur API integration will replace this when you are ready to deploy for real.
    """
    settings = settings or OrchestratorSettings()

    if ticket.patch is None:
        return await memory.mark_failed(ticket, "Deploy requires a patch")

    ticket.deploy_url = settings.target_staging_url.rstrip("/")
    ticket.status = "deployed"
    return await memory.save(ticket)


@agent.reasoner()
async def deploy(ticket_id: str) -> dict:
    memory = TicketMemory()
    ticket = await memory.get(UUID(ticket_id))
    if ticket is None:
        return {"ok": False, "error": "ticket_not_found"}

    result = await deploy_ticket(ticket, memory)
    return {
        "ok": result.status == "deployed",
        "ticket_id": str(result.id),
        "deploy_url": result.deploy_url,
    }
