"""Pipeline orchestration tests."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from pipeline import run_pipeline  # noqa: E402
from schemas import Patch, ReproArtifact, Ticket  # noqa: E402


@pytest.mark.asyncio
async def test_pipeline_stops_on_triage_failure():
    ticket = Ticket(source="slack", raw_text="hi", author_id="u")
    memory = AsyncMock()

    with patch("pipeline.triage_ticket", AsyncMock(return_value=ticket)) as triage:
        ticket.status = "failed"
        ticket.failure_reason = "noise"
        triage.return_value = ticket
        result = await run_pipeline(ticket, memory)

    assert result.status == "failed"


@pytest.mark.asyncio
async def test_pipeline_runs_through_deploy():
    ticket = Ticket(source="slack", raw_text="bug bug bug", author_id="u")
    memory = AsyncMock()
    memory.save = AsyncMock(side_effect=lambda t: t)

    triaged = ticket.model_copy(update={"status": "triaged", "classification": "bug"})
    reproduced = triaged.model_copy(
        update={
            "status": "reproduced",
            "repro_artifact": ReproArtifact(success=True),
        }
    )
    patched = reproduced.model_copy(
        update={
            "status": "patched",
            "patch": Patch(
                pr_url="https://github.com/o/r/pull/1",
                branch="b",
                files_changed=[],
                diff="",
                tests_passed=True,
            ),
        }
    )
    deployed = patched.model_copy(
        update={"status": "deployed", "deploy_url": "http://localhost:3000"}
    )

    with (
        patch("pipeline.triage_ticket", AsyncMock(return_value=triaged)),
        patch("pipeline.repro_ticket", AsyncMock(return_value=reproduced)),
        patch("pipeline.patch_ticket", AsyncMock(return_value=patched)),
        patch("agents.deploy.deploy_ticket", AsyncMock(return_value=deployed)),
    ):
        result = await run_pipeline(ticket, memory)

    assert result.status == "deployed"
    assert result.deploy_url == "http://localhost:3000"
