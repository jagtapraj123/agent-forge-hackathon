"""Sequential pipeline: triage → repro → patch → deploy (no Zeabur yet)."""

from __future__ import annotations

import logging
from typing import Awaitable, Callable, Optional

from agents.patch import patch_ticket
from agents.repro import repro_ticket
from agents.triage import triage_ticket
from config import OrchestratorSettings
from memory import TicketMemory
from schemas import Ticket

logger = logging.getLogger(__name__)

NotifyFn = Callable[[str], Awaitable[None]]


async def run_pipeline(
    ticket: Ticket,
    memory: TicketMemory,
    *,
    settings: Optional[OrchestratorSettings] = None,
    notify: Optional[NotifyFn] = None,
) -> Ticket:
    """Run the full ShadowPM pipeline on one ticket."""
    settings = settings or OrchestratorSettings()

    async def _say(msg: str) -> None:
        logger.info(msg)
        if notify:
            await notify(msg)

    await _say("🔍 Triage started…")
    ticket = await triage_ticket(ticket, memory)
    if ticket.classification:
        await _say(f"Triage: **{ticket.classification}** → `{ticket.status}`")
    if ticket.status == "failed":
        await _say(f"Stopped: {ticket.failure_reason or 'dropped or duplicate'}")
        return ticket

    if settings.repro_headed:
        await _say(
            "🎭 Repro started — a Chromium window will open on this machine; "
            "watch it fill the form and submit."
        )
    else:
        await _say("🎭 Repro started…")
    ticket = await repro_ticket(ticket, memory, settings=settings)
    if ticket.status == "failed":
        await _say(f"Repro failed: {ticket.failure_reason}")
        return ticket
    if ticket.status != "reproduced":
        await _say(f"Repro incomplete (status={ticket.status})")
        return ticket
    await _say("✅ Bug reproduced — evidence captured")

    await _say("🔧 Patch started (Expert Panel)…")
    ticket = await patch_ticket(ticket, memory, settings=settings)
    if ticket.status == "failed":
        await _say(f"Patch failed: {ticket.failure_reason}")
        return ticket
    if ticket.patch:
        if settings.github_push_pr:
            await _say(f"📬 Pull request opened: {ticket.patch.pr_url}")
        else:
            await _say(
                f"📬 PR request sent (local patch only — not pushed to GitHub): "
                f"{ticket.patch.pr_url}"
            )

    await _say("🚀 Deploy (local staging — Zeabur skipped)…")
    from agents.deploy import deploy_ticket

    ticket = await deploy_ticket(ticket, memory, settings=settings)
    if ticket.deploy_url:
        await _say(f"Fix live at {ticket.deploy_url} 👇")
    return ticket
