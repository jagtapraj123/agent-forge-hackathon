"""Validate Qoder patches and run target repo tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

ALLOWED_PATCH_PREFIXES = ("customer_app/",)
BLOCKED_PATCH_PARTS = (
    ".env",
    ".venv/",
    "__pycache__/",
    "node_modules/",
    ".playwright-browsers/",
)


class PatchValidationError(ValueError):
    """Raised when Qoder produced an unsafe or unusable diff."""


def changed_files(repo_root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    files: list[str] = []
    for line in result.stdout.splitlines():
        if not line:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        if path:
            files.append(path)
    return files


def validate_qoder_changes(
    repo_root: Path, *, baseline: set[str] | None = None
) -> list[str]:
    baseline = baseline or set()
    files = [path for path in changed_files(repo_root) if path not in baseline]
    if not files:
        raise PatchValidationError("Qoder did not produce any file changes")

    invalid = [path for path in files if not _is_allowed_patch_path(path)]
    if invalid:
        joined = ", ".join(sorted(invalid))
        raise PatchValidationError(f"Qoder changed files outside customer_app/: {joined}")

    return files


async def run_tests(
    repo_root: Path,
    *,
    cwd: str = "customer_app",
    command: tuple[str, ...] = ("npm", "run", "build"),
) -> bool:
    try:
        subprocess.run(
            list(command),
            cwd=repo_root / cwd,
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


def _is_allowed_patch_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    if normalized.startswith("/") or ".." in normalized.split("/"):
        return False
    if not normalized.startswith(ALLOWED_PATCH_PREFIXES):
        return False
    return not any(part in normalized for part in BLOCKED_PATCH_PARTS)
