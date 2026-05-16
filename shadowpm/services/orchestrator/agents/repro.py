"""Repro Agent — Actionbook + Playwright → ReproArtifact."""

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
from repro_runner import ReproRunner  # noqa: E402
from schemas import Ticket  # noqa: E402

agent = Agent(
    node_id="shadowpm-repro",
    agentfield_server=OrchestratorSettings().agentfield_server,
    dev_mode=True,
)

MAX_REPRO_ATTEMPTS = 2


async def repro_ticket(
    ticket: Ticket,
    memory: TicketMemory,
    *,
    settings: OrchestratorSettings | None = None,
    runner: ReproRunner | None = None,
) -> Ticket:
    """
    Execute repro plan; persist artifact screenshots to local storage.

    Hard rules:
    - Requires ticket.repro_plan and classification == bug
    - Max 2 attempts; then status=failed
    - success=False on artifact → retry once, then status=failed
    """
    settings = settings or OrchestratorSettings()
    runner = runner or ReproRunner(settings=settings)

    if ticket.classification != "bug" or ticket.repro_plan is None:
        return await memory.mark_failed(
            ticket, "Repro requires triaged bug with repro_plan"
        )

    if ticket.repro_attempts >= MAX_REPRO_ATTEMPTS:
        return await memory.mark_failed(
            ticket, f"Repro failed after {MAX_REPRO_ATTEMPTS} attempts"
        )

    plan = ticket.repro_plan
    if not plan.target_url:
        plan.target_url = settings.target_staging_url

    ticket.repro_attempts += 1

    login_email = settings.target_test_account_email or None
    login_password = settings.target_test_account_password or None

    run = await runner.run(
        plan,
        login_email=login_email,
        login_password=login_password,
    )

    screenshot_ids: list[str] = []
    for idx, capture in enumerate(run.captures):
        object_id = await memory.store_repro_screenshot(
            ticket.id, step_index=idx, content=capture.screenshot_png
        )
        screenshot_ids.append(object_id)

    artifact = run.artifact
    artifact.screenshots = screenshot_ids
    ticket.repro_artifact = artifact

    if artifact.success:
        ticket.status = "reproduced"
        return await memory.save(ticket)

    if ticket.repro_attempts < MAX_REPRO_ATTEMPTS:
        ticket.repro_artifact = None
        return await memory.save(ticket)

    ticket.status = "failed"
    ticket.failure_reason = (
        "Could not reproduce bug after 2 attempts — unreproducible"
    )
    return await memory.save(ticket)


@agent.reasoner()
async def repro(ticket_id: str) -> dict:
    memory = TicketMemory()
    ticket = await memory.get(UUID(ticket_id))
    if ticket is None:
        return {"ok": False, "error": "ticket_not_found"}

    result = await repro_ticket(ticket, memory)
    return {
        "ok": True,
        "ticket_id": str(result.id),
        "status": result.status,
        "repro_success": bool(
            result.repro_artifact and result.repro_artifact.success
        ),
        "attempts": result.repro_attempts,
    }
