"""Patch agent unit tests."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from agents.patch import patch_ticket  # noqa: E402
from qoder_client import PatchPlan, FileEdit  # noqa: E402
from schemas import ReproArtifact, ReproPlan, Ticket, ActionStep  # noqa: E402
from github_client import build_pr_body  # noqa: E402


def test_pr_body_includes_required_sections():
    body = build_pr_body(
        complaint="order broken",
        repro_steps=[{"action": "click", "selector": "#btn"}],
        screenshot_urls=["https://x.com/s.png"],
        console_errors=["TypeError: x"],
        network_failures=[],
        failing_selector="#btn",
        patch_summary="fix button",
    )
    assert "Repro steps" in body
    assert "screenshot" in body.lower()
    assert "Console errors" in body
    assert "TypeError" in body


@pytest.mark.asyncio
async def test_patch_blocked_without_repro():
    ticket = Ticket(
        source="slack",
        raw_text="x",
        author_id="u",
        classification="bug",
        status="triaged",
        repro_artifact=ReproArtifact(success=False),
    )
    memory = MagicMock()

    async def _fail(t, reason: str):
        t.status = "failed"
        t.failure_reason = reason
        return t

    memory.mark_failed = AsyncMock(side_effect=_fail)

    result = await patch_ticket(ticket, memory)
    memory.mark_failed.assert_awaited()
    assert "ReproArtifact" in (result.failure_reason or "")


@pytest.mark.asyncio
async def test_patch_success_mocked_git():
    ticket = Ticket(
        id=uuid4(),
        source="slack",
        raw_text="create order fails",
        author_id="u",
        classification="bug",
        status="reproduced",
        repro_plan=ReproPlan(
            target_url="http://localhost:3000/sales",
            steps=[ActionStep(action="navigate", url="http://localhost:3000/sales")],
            expected_failure="no success",
        ),
        repro_artifact=ReproArtifact(
            success=True,
            console_errors=["error"],
            failing_selector=".alert-success",
        ),
    )

    memory = MagicMock()
    memory.resolve_artifact_urls = AsyncMock(return_value=["https://img/1.png"])
    memory.save = AsyncMock(side_effect=lambda t: t)

    mock_plan = PatchPlan(
        summary="test fix",
        files=[FileEdit(path="customer_app/README.md", content="# OrderFlow\n")],
    )

    repo = Path(__file__).resolve().parents[3]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.expert_panel_patch_plan", AsyncMock(return_value=mock_plan)),
        patch("agents.patch.git_create_branch"),
        patch("agents.patch.apply_patch_plan", return_value=["customer_app/README.md"]),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch("agents.patch.git_diff_stat", return_value=("diff text", ["customer_app/README.md"])),
        patch("agents.patch.git_push"),
    ):
        result = await patch_ticket(ticket, memory)

    assert result.status == "patched"
    assert result.patch is not None
    assert result.patch.tests_passed is True
    assert "compare" in result.patch.pr_url or "pull" in result.patch.pr_url
