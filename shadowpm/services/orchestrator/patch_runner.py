"""Apply patch plan and run target repo tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

from qoder_client import FileEdit, PatchPlan


def apply_patch_plan(repo_root: Path, plan: PatchPlan) -> list[str]:
    written: list[str] = []
    for edit in plan.files:
        target = repo_root / edit.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(edit.content)
        written.append(edit.path)
    return written


async def run_tests(repo_root: Path, plan: PatchPlan) -> bool:
    cwd = repo_root / plan.cwd
    cmd = plan.test_command.split()
    try:
        subprocess.run(
            cmd,
            cwd=cwd,
            check=True,
            capture_output=True,
            timeout=300,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


def collect_file_snippets(repo_root: Path, paths: list[str], *, max_bytes: int = 12000) -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in paths:
        p = repo_root / rel
        if p.is_file():
            out[rel] = p.read_text()[:max_bytes]
    return out


def default_context_files(repo_root: Path) -> list[str]:
    candidates = [
        "customer_app/src/components/CreateOrderForm.tsx",
        "customer_app/src/app/api/orders/route.ts",
        "customer_app/src/lib/orders.ts",
    ]
    return [c for c in candidates if (repo_root / c).exists()]
