"""Qoder CLI integration for reproduced bug fixes."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

_SHARED = Path(__file__).resolve().parents[1] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from config import OrchestratorSettings  # noqa: E402
from pydantic import BaseModel  # noqa: E402


class QoderPatchResult(BaseModel):
    summary: str
    stdout: str = ""
    stderr: str = ""


class QoderExecutionError(RuntimeError):
    """Raised when Qoder cannot produce a patch."""


async def run_qoder_bug_fix(
    *,
    repo_root: Path,
    complaint: str,
    repro_context: dict[str, Any],
    repo_tree: str,
    settings: OrchestratorSettings | None = None,
) -> QoderPatchResult:
    """Run Qoder headlessly against the repo and let it edit files in place."""
    settings = settings or OrchestratorSettings()
    if not settings.qoder_personal_access_token:
        raise QoderExecutionError("QODER_PERSONAL_ACCESS_TOKEN is not configured")

    prompt = build_qoder_bugfix_prompt(
        complaint=complaint,
        repro_context=repro_context,
        repo_tree=repo_tree,
    )
    command = [
        settings.qoder_cli_bin,
        "-w",
        str(repo_root),
        "-p",
        prompt,
        "--output-format=json",
        "--max-turns",
        str(settings.qoder_max_turns),
        "--model",
        settings.qoder_model,
    ]
    env = os.environ.copy()
    env["QODER_PERSONAL_ACCESS_TOKEN"] = settings.qoder_personal_access_token

    try:
        result = await asyncio.to_thread(
            subprocess.run,
            command,
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=900,
        )
    except FileNotFoundError as exc:
        raise QoderExecutionError(
            f"{settings.qoder_cli_bin} was not found; install Qoder CLI first"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise QoderExecutionError("Qoder CLI timed out before producing a patch") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise QoderExecutionError(f"Qoder CLI failed: {detail[:1000]}")

    return QoderPatchResult(
        summary=_summary_from_output(result.stdout),
        stdout=result.stdout,
        stderr=result.stderr,
    )


def build_qoder_bugfix_prompt(
    *,
    complaint: str,
    repro_context: dict[str, Any],
    repo_tree: str,
) -> str:
    return f"""You are ShadowPM's bug-fixing agent for the OrderFlow target app.

Fix the reproduced customer bug using Qoder CLI headless mode.

Hard constraints:
- Edit only files under customer_app/.
- Do not edit shadowpm/.env, secrets, runtime data, node_modules, .venv, or generated caches.
- Keep the patch focused on the reproduced bug.
- Apply fixes directly in the current working tree (the running dev server must pick them up).
- Do not create commits, branches, pull requests, or run git checkout / git switch.
- Do not run destructive git commands.
- Prefer the existing app patterns over new abstractions.
- You MUST modify at least one file on disk before finishing.
- After editing, summarize the fix and mention any tests you ran.

If repro shows HTTP 404 on POST /api/order (not /api/orders), fix customer_app/src/components/CreateOrderForm.tsx:
change fetch("/api/order" to fetch("/api/orders".

Customer complaint:
{complaint}

Repro evidence:
{json.dumps(repro_context, indent=2)}

Relevant target files:
{repo_tree[:8000]}
"""


def _summary_from_output(stdout: str) -> str:
    text = stdout.strip()
    if not text:
        return "Qoder generated bug fix"
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return text.splitlines()[0][:200]
    if isinstance(payload, dict):
        for key in ("summary", "result", "message", "content", "output"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip().splitlines()[0][:200]
    return "Qoder generated bug fix"
