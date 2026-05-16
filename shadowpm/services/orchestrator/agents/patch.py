"""Patch Agent — Qoder Expert Panel + Qwen3-Coder → branch + PR."""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import UUID

_SHARED = Path(__file__).resolve().parents[2] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from agentfield import Agent  # noqa: E402
from config import OrchestratorSettings  # noqa: E402
from github_client import (  # noqa: E402
    GitHubClient,
    build_pr_body,
    git_commit_paths,
    git_create_branch,
    git_diff_stat,
    git_push,
)
from memory import TicketMemory  # noqa: E402
from patch_runner import (  # noqa: E402
    apply_patch_plan,
    collect_file_snippets,
    default_context_files,
    run_tests,
)
from qoder_client import expert_panel_patch_plan  # noqa: E402
from schemas import Patch, Ticket  # noqa: E402
from target_app import REPO_ROOT  # noqa: E402

agent = Agent(
    node_id="shadowpm-patch",
    agentfield_server=OrchestratorSettings().agentfield_server,
    dev_mode=True,
)


def _repro_context(ticket: Ticket) -> dict:
    art = ticket.repro_artifact
    assert art is not None
    plan = ticket.repro_plan
    return {
        "success": art.success,
        "console_errors": art.console_errors,
        "network_failures": art.network_failures,
        "failing_selector": art.failing_selector,
        "screenshots": art.screenshots,
        "expected_failure": plan.expected_failure if plan else None,
        "steps": [s.model_dump(mode="json") for s in plan.steps] if plan else [],
    }


async def patch_ticket(
    ticket: Ticket,
    memory: TicketMemory,
    *,
    settings: OrchestratorSettings | None = None,
) -> Ticket:
    """
    Generate and land a patch PR. Requires successful ReproArtifact (hard rule).
    """
    settings = settings or OrchestratorSettings()

    if not ticket.can_patch():
        return await memory.mark_failed(
            ticket,
            "Patch blocked: missing successful ReproArtifact",
        )

    repo_root = REPO_ROOT
    if not (repo_root / ".git").exists():
        return await memory.mark_failed(ticket, "Monorepo git root not found")

    repro_ctx = _repro_context(ticket)
    snippets = collect_file_snippets(
        repo_root, default_context_files(repo_root)
    )
    tree = subprocess_tree(repo_root)

    from llm import TokenRouterClient

    plan = await expert_panel_patch_plan(
        complaint=ticket.raw_text,
        repro_context=repro_ctx,
        repo_tree=tree,
        file_snippets=snippets,
        llm=TokenRouterClient(),
    )

    branch = f"shadowpm/fix-{str(ticket.id)[:8]}"
    git_create_branch(repo_root, branch)

    written = apply_patch_plan(repo_root, plan)
    tests_passed = await run_tests(repo_root, plan)
    if not tests_passed:
        subprocess_run_quiet(["git", "checkout", "main"], repo_root)
        subprocess_run_quiet(["git", "reset", "--hard"], repo_root)
        return await memory.mark_failed(ticket, "Target repo tests failed — patch rejected")

    commit_msg = f"fix(shadowpm): {plan.summary[:72]}"
    git_commit_paths(repo_root, written, commit_msg)
    diff, files_changed = git_diff_stat(repo_root)

    screenshot_urls = await memory.resolve_artifact_urls(ticket.repro_artifact)  # type: ignore[arg-type]

    pr_body = build_pr_body(
        complaint=ticket.raw_text,
        repro_steps=repro_ctx["steps"],
        screenshot_urls=screenshot_urls,
        console_errors=ticket.repro_artifact.console_errors,  # type: ignore[union-attr]
        network_failures=ticket.repro_artifact.network_failures,  # type: ignore[union-attr]
        failing_selector=ticket.repro_artifact.failing_selector,  # type: ignore[union-attr]
        patch_summary=plan.summary,
    )

    gh = GitHubClient()
    if gh.configured:
        try:
            git_push(repo_root, branch)
        except Exception as exc:
            return await memory.mark_failed(ticket, f"git push failed: {exc}")

    pr_url = await gh.create_pull_request(
        repo_url=settings.target_repo_url,
        branch=branch,
        base="main",
        title=f"[ShadowPM] {plan.summary[:60]}",
        body=pr_body,
    )

    ticket.patch = Patch(
        pr_url=pr_url,
        branch=branch,
        files_changed=files_changed,
        diff=diff[:50_000],
        tests_passed=True,
    )
    ticket.status = "patched"
    return await memory.save(ticket)


def subprocess_tree(repo_root: Path, *, limit: int = 80) -> str:
    import subprocess

    result = subprocess.run(
        ["git", "ls-files", "customer_app/src", "customer_app/prisma"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    lines = result.stdout.splitlines()[:limit]
    return "\n".join(lines)


def subprocess_run_quiet(cmd: list[str], cwd: Path) -> None:
    import subprocess

    subprocess.run(cmd, cwd=cwd, capture_output=True)


@agent.reasoner()
async def patch(ticket_id: str) -> dict:
    memory = TicketMemory()
    ticket = await memory.get(UUID(ticket_id))
    if ticket is None:
        return {"ok": False, "error": "ticket_not_found"}

    result = await patch_ticket(ticket, memory)
    return {
        "ok": result.status == "patched",
        "ticket_id": str(result.id),
        "status": result.status,
        "pr_url": result.patch.pr_url if result.patch else None,
    }
