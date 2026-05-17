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
from config import OrchestratorSettings  # noqa: E402
from patch_runner import PatchValidationError, validate_qoder_changes  # noqa: E402
from qoder_client import QoderExecutionError, QoderPatchResult, run_qoder_bug_fix  # noqa: E402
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
async def test_patch_uses_fallback_when_qoder_makes_no_changes():
    ticket = _reproduced_ticket()
    ticket.repro_artifact.network_failures = [
        {"url": "http://localhost:3000/api/order", "status": 404, "method": "POST"}
    ]
    memory = _memory()
    repo = Path(__file__).resolve().parents[4]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.run_qoder_bug_fix",
            AsyncMock(return_value=QoderPatchResult(summary="no edits")),
        ),
        patch(
            "agents.patch.validate_qoder_changes",
            side_effect=PatchValidationError("Qoder did not produce any file changes"),
        ),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch(
            "agents.patch.git_diff_stat",
            return_value=("diff", ["customer_app/src/components/CreateOrderForm.tsx"]),
        ),
        patch("agents.patch.git_rev_parse", return_value="abc123"),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=(
                ["customer_app/src/components/CreateOrderForm.tsx"],
                "Hardcoded fix: CreateOrderForm POST /api/orders",
            ),
        ),
        patch(
            "agents.patch.customer_app_create_order_api_fixed",
            return_value=True,
        ),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=False),
    ):
        settings = OrchestratorSettings(qoder_personal_access_token="test-token")
        result = await patch_ticket(ticket, memory, settings=settings)

    assert result.status == "patched"


@pytest.mark.asyncio
async def test_patch_success_mocked_git():
    ticket = _reproduced_ticket()
    memory = _memory()
    repo = Path(__file__).resolve().parents[4]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.run_qoder_bug_fix",
            AsyncMock(return_value=QoderPatchResult(summary="test fix")),
        ),
        patch("agents.patch.validate_qoder_changes", return_value=["customer_app/README.md"]),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch("agents.patch.git_diff_stat", return_value=("diff text", ["customer_app/README.md"])),
        patch("agents.patch.git_rev_parse", return_value="abc123"),
        patch("agents.patch.customer_app_create_order_api_fixed", return_value=True),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=False),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=([], "Create-order API path already correct"),
        ),
    ):
        result = await patch_ticket(ticket, memory)

    assert result.status == "patched"
    assert result.patch is not None
    assert result.patch.tests_passed is True
    assert result.patch.branch == "main"
    assert "compare" in result.patch.pr_url or "pull" in result.patch.pr_url


@pytest.mark.asyncio
async def test_patch_pushes_when_github_token_set_without_flag():
    ticket = _reproduced_ticket()
    memory = _memory()
    repo = Path(__file__).resolve().parents[4]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    gh = MagicMock()
    gh.configured = True
    gh.create_pull_request = AsyncMock(return_value="https://github.com/o/r/pull/2")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.run_qoder_bug_fix",
            AsyncMock(return_value=QoderPatchResult(summary="test fix")),
        ),
        patch(
            "agents.patch.validate_qoder_changes",
            return_value=["customer_app/src/components/CreateOrderForm.tsx"],
        ),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch("agents.patch.git_diff_stat", return_value=("diff", ["customer_app/src/components/CreateOrderForm.tsx"])),
        patch("agents.patch.git_rev_parse", return_value="abc123"),
        patch("agents.patch.git_push_ref") as push_ref,
        patch("agents.patch.GitHubClient", return_value=gh),
        patch("agents.patch.customer_app_create_order_api_fixed", return_value=True),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=False),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=([], "Create-order API path already correct"),
        ),
    ):
        settings = OrchestratorSettings(
            qoder_personal_access_token="test-token",
            github_token="ghp_test",
            github_push_pr=False,
        )
        result = await patch_ticket(ticket, memory, settings=settings)

    assert result.status == "patched"
    push_ref.assert_called_once()
    gh.create_pull_request.assert_awaited_once()


@pytest.mark.asyncio
async def test_patch_pushes_remote_branch_without_checkout_switch():
    ticket = _reproduced_ticket()
    memory = _memory()
    repo = Path(__file__).resolve().parents[4]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    gh = MagicMock()
    gh.configured = True
    gh.create_pull_request = AsyncMock(return_value="https://github.com/o/r/pull/1")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.run_qoder_bug_fix",
            AsyncMock(return_value=QoderPatchResult(summary="test fix")),
        ),
        patch("agents.patch.validate_qoder_changes", return_value=["customer_app/README.md"]),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch("agents.patch.git_diff_stat", return_value=("diff text", ["customer_app/README.md"])),
        patch("agents.patch.git_rev_parse", return_value="abc123"),
        patch("agents.patch.git_push_ref") as push_ref,
        patch("agents.patch.GitHubClient", return_value=gh),
        patch("agents.patch.customer_app_create_order_api_fixed", return_value=True),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=False),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=([], "Create-order API path already correct"),
        ),
    ):
        settings = OrchestratorSettings(
            qoder_personal_access_token="test-token",
            github_token="ghp_test",
            github_push_pr=True,
        )
        result = await patch_ticket(ticket, memory, settings=settings)

    assert result.status == "patched"
    assert result.patch is not None
    assert result.patch.branch.startswith("shadowpm/fix-")
    push_ref.assert_called_once()
    assert push_ref.call_args[0][1].startswith("HEAD:shadowpm/fix-")
    gh.create_pull_request.assert_awaited_once()


@pytest.mark.asyncio
async def test_patch_uses_hardcoded_when_qoder_not_configured():
    ticket = _reproduced_ticket()
    memory = _memory()
    repo = Path(__file__).resolve().parents[4]
    if not (repo / ".git").exists():
        pytest.skip("not a git repo")

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch("agents.patch.run_tests", AsyncMock(return_value=True)),
        patch("agents.patch.git_commit_paths", return_value="abc123"),
        patch(
            "agents.patch.git_diff_stat",
            return_value=("diff", ["customer_app/src/components/CreateOrderForm.tsx"]),
        ),
        patch("agents.patch.git_rev_parse", return_value="abc123"),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=(
                ["customer_app/src/components/CreateOrderForm.tsx"],
                "Hardcoded fix: CreateOrderForm POST /api/orders",
            ),
        ),
        patch("agents.patch.customer_app_create_order_api_fixed", return_value=True),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=False),
    ):
        settings = OrchestratorSettings(qoder_personal_access_token="")
        result = await patch_ticket(ticket, memory, settings=settings)

    assert result.status == "patched"
    assert result.patch is not None
    assert "Hardcoded" in (result.patch.diff or "") or result.patch.files_changed


@pytest.mark.asyncio
async def test_patch_fails_when_no_customer_app_fix_possible():
    ticket = _reproduced_ticket()
    memory = _memory()
    memory.mark_failed = AsyncMock(side_effect=_mark_failed)
    repo = Path(__file__).resolve().parents[4]

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.ensure_customer_app_bug_fixed",
            return_value=([], ""),
        ),
        patch("agents.patch.apply_create_order_api_fix", return_value=None),
        patch("agents.patch.customer_app_create_order_api_fixed", return_value=False),
        patch("agents.patch.customer_app_has_create_order_api_bug", return_value=True),
    ):
        settings = OrchestratorSettings(qoder_personal_access_token="")
        result = await patch_ticket(ticket, memory, settings=settings)

    assert result.status == "failed"
    assert "customer_app" in (result.failure_reason or "").lower()


@pytest.mark.asyncio
async def test_patch_rejects_unsafe_qoder_changes():
    ticket = _reproduced_ticket()
    memory = _memory()
    memory.mark_failed = AsyncMock(side_effect=_mark_failed)
    repo = Path(__file__).resolve().parents[4]

    with (
        patch("agents.patch.REPO_ROOT", repo),
        patch("agents.patch.git_current_branch", return_value="main"),
        patch("agents.patch.changed_files", return_value=[]),
        patch(
            "agents.patch.run_qoder_bug_fix",
            AsyncMock(return_value=QoderPatchResult(summary="unsafe fix")),
        ),
        patch(
            "agents.patch.validate_qoder_changes",
            side_effect=PatchValidationError("Qoder changed files outside customer_app/: shadowpm/.env"),
        ),
    ):
        result = await patch_ticket(ticket, memory)

    assert result.status == "failed"
    assert "outside customer_app" in (result.failure_reason or "")


@pytest.mark.asyncio
async def test_run_qoder_bug_fix_requires_token():
    settings = OrchestratorSettings(qoder_personal_access_token="")

    with pytest.raises(QoderExecutionError, match="QODER_PERSONAL_ACCESS_TOKEN"):
        await run_qoder_bug_fix(
            repo_root=Path(__file__).resolve().parents[4],
            complaint="bug",
            repro_context={"success": True},
            repo_tree="customer_app/src/page.tsx",
            settings=settings,
        )


def test_validate_qoder_changes_rejects_no_diff():
    repo = Path(__file__).resolve().parents[4]
    with patch("patch_runner.changed_files", return_value=[]):
        with pytest.raises(PatchValidationError, match="did not produce"):
            validate_qoder_changes(repo)


def test_validate_qoder_changes_rejects_out_of_scope_file():
    repo = Path(__file__).resolve().parents[4]
    with patch("patch_runner.changed_files", return_value=["shadowpm/.env"]):
        with pytest.raises(PatchValidationError, match="outside customer_app"):
            validate_qoder_changes(repo)


def _reproduced_ticket() -> Ticket:
    return Ticket(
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


def _memory() -> MagicMock:
    memory = MagicMock()
    memory.resolve_artifact_urls = AsyncMock(return_value=["https://img/1.png"])
    memory.save = AsyncMock(side_effect=lambda t: t)
    memory.mark_failed = AsyncMock(side_effect=_mark_failed)
    return memory


async def _mark_failed(ticket: Ticket, reason: str) -> Ticket:
    ticket.status = "failed"
    ticket.failure_reason = reason
    return ticket
