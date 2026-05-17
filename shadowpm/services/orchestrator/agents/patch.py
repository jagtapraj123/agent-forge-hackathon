"""Patch Agent — Qoder CLI in-place edits → optional remote PR branch."""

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
    GitHubSettings,
    build_compare_url,
    build_pr_body,
    git_commit_paths,
    git_current_branch,
    git_diff_stat,
    git_push_ref,
    git_rev_parse,
)
from memory import TicketMemory  # noqa: E402
from patch_fallback import (  # noqa: E402
    apply_create_order_api_fix,
    customer_app_create_order_api_fixed,
    customer_app_has_create_order_api_bug,
    ensure_customer_app_bug_fixed,
)
from patch_runner import (  # noqa: E402
    PatchValidationError,
    changed_files,
    run_tests,
    validate_qoder_changes,
)
from qoder_client import QoderExecutionError, run_qoder_bug_fix  # noqa: E402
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
    tree = subprocess_tree(repo_root)

    # Apply on the checked-out branch so OrderFlow dev (npm run dev) hot-reloads.
    working_branch = git_current_branch(repo_root)
    remote_pr_branch = f"shadowpm/fix-{str(ticket.id)[:8]}"

    baseline = set(changed_files(repo_root))
    summary = "ShadowPM patch"
    written: list[str] = []
    qoder_attempted = False

    if settings.qoder_personal_access_token:
        qoder_attempted = True
        try:
            qoder_result = await run_qoder_bug_fix(
                repo_root=repo_root,
                complaint=ticket.raw_text,
                repro_context=repro_ctx,
                repo_tree=tree,
                settings=settings,
            )
            written = validate_qoder_changes(repo_root, baseline=baseline)
            summary = qoder_result.summary
            if written and customer_app_has_create_order_api_bug(repo_root):
                # Qoder edited files but left the usual /api/order typo — discard for hardcoded fix.
                written = []
                summary = f"Qoder changes did not fix API path; {summary}"
        except PatchValidationError as exc:
            if "did not produce" not in str(exc):
                return await memory.mark_failed(ticket, f"Patch failed: {exc}")
        except QoderExecutionError as exc:
            summary = f"Qoder unavailable ({exc})"

    hardcoded_paths, hardcoded_summary = ensure_customer_app_bug_fixed(
        repo_root,
        repro_ctx,
        complaint=ticket.raw_text,
    )
    if hardcoded_paths:
        written = list(dict.fromkeys([*written, *hardcoded_paths]))
        summary = hardcoded_summary
    elif hardcoded_summary and not written:
        summary = hardcoded_summary

    if not written and not customer_app_create_order_api_fixed(repo_root):
        last_chance = apply_create_order_api_fix(repo_root)
        if last_chance:
            written = last_chance
            summary = "Hardcoded fix: CreateOrderForm POST /api/orders"
        else:
            detail = "Qoder produced no usable customer_app changes"
            if qoder_attempted:
                detail = f"{detail} and hardcoded API fix could not be applied"
            return await memory.mark_failed(ticket, f"Patch failed: {detail}")

    if customer_app_has_create_order_api_bug(repo_root):
        return await memory.mark_failed(
            ticket,
            "Patch failed: customer_app still POSTs to /api/order",
        )

    tests_passed = await run_tests(repo_root)
    if not tests_passed:
        return await memory.mark_failed(ticket, "Target repo tests failed — patch rejected")

    commit_msg = f"fix(shadowpm): {summary[:72]}"
    try:
        if written:
            git_commit_paths(repo_root, written, commit_msg)
    except RuntimeError as exc:
        return await memory.mark_failed(ticket, f"git commit failed: {exc}")
    diff, files_changed = git_diff_stat(repo_root)
    if written and not files_changed:
        files_changed = written

    screenshot_urls = await memory.resolve_artifact_urls(ticket.repro_artifact)  # type: ignore[arg-type]

    pr_body = build_pr_body(
        complaint=ticket.raw_text,
        repro_steps=repro_ctx["steps"],
        screenshot_urls=screenshot_urls,
        console_errors=ticket.repro_artifact.console_errors,  # type: ignore[union-attr]
        network_failures=ticket.repro_artifact.network_failures,  # type: ignore[union-attr]
        failing_selector=ticket.repro_artifact.failing_selector,  # type: ignore[union-attr]
        patch_summary=summary,
    )

    base = settings.github_default_branch
    gh = GitHubClient(GitHubSettings(github_token=settings.github_token))
    pr_title = f"[ShadowPM] {summary[:60]}"

    should_push_pr = settings.github_push_pr or bool(settings.github_token)
    if should_push_pr and gh.configured:
        try:
            git_push_ref(repo_root, f"HEAD:{remote_pr_branch}")
        except Exception as exc:
            return await memory.mark_failed(ticket, f"git push failed: {exc}")
        pr_url = await gh.create_pull_request(
            repo_url=settings.target_repo_url,
            branch=remote_pr_branch,
            base=base,
            title=pr_title,
            body=pr_body,
        )
        patch_branch = remote_pr_branch
    else:
        # Local fix on the running checkout; compare link for review only.
        head_ref = (
            git_rev_parse(repo_root)
            if working_branch == base
            else working_branch
        )
        pr_url = build_compare_url(settings.target_repo_url, head_ref, base=base)
        patch_branch = working_branch

    ticket.patch = Patch(
        pr_url=pr_url,
        branch=patch_branch,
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
