"""GitHub API — branch, push, pull request."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from target_app import REPO_ROOT

_SHADOWPM_ENV = REPO_ROOT / "shadowpm" / ".env"


class GitHubSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_SHADOWPM_ENV) if _SHADOWPM_ENV.is_file() else None,
        extra="ignore",
        populate_by_name=True,
    )

    github_token: str = Field(default="", validation_alias="GITHUB_TOKEN")


def build_compare_url(repo_url: str, branch: str, *, base: str = "main") -> str:
    """Draft PR link — no GitHub API call and branch need not exist on remote."""
    owner, repo = parse_github_repo(repo_url)
    return f"https://github.com/{owner}/{repo}/compare/{base}...{branch}?expand=1"


def parse_github_repo(url: str) -> tuple[str, str]:
    """Return (owner, repo) from https://github.com/owner/repo."""
    path = urlparse(url).path.strip("/")
    parts = path.split("/")
    if len(parts) < 2:
        raise ValueError(f"Invalid GitHub repo URL: {url}")
    return parts[0], parts[1]


class GitHubClient:
    def __init__(self, settings: GitHubSettings | None = None) -> None:
        self._settings = settings or GitHubSettings()

    @property
    def configured(self) -> bool:
        return bool(self._settings.github_token)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._settings.github_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def create_pull_request(
        self,
        *,
        repo_url: str,
        branch: str,
        base: str,
        title: str,
        body: str,
    ) -> str:
        """Open a real PR on GitHub (push must already have run)."""
        owner, repo = parse_github_repo(repo_url)
        if not self.configured:
            return build_compare_url(repo_url, branch, base=base)

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"https://api.github.com/repos/{owner}/{repo}/pulls",
                headers=self._headers(),
                json={"title": title, "head": branch, "base": base, "body": body},
            )
            if response.status_code >= 400:
                raise RuntimeError(
                    f"GitHub PR failed ({response.status_code}): {response.text}"
                )
            return response.json()["html_url"]


def git_create_branch(repo_root: Path, branch: str, base: str = "main") -> None:
    subprocess.run(
        ["git", "checkout", base],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "checkout", "-B", branch],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )


def git_commit_paths(repo_root: Path, paths: list[str], message: str) -> str:
    """Stage only the listed repo-relative paths (never `git add -A`)."""
    for path in paths:
        subprocess.run(["git", "add", "--", path], cwd=repo_root, check=True, capture_output=True)
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        return ""
    subprocess.run(
        ["git", "commit", "-m", message],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def git_push(repo_root: Path, branch: str, remote: str = "origin") -> None:
    subprocess.run(
        ["git", "push", "-u", remote, branch],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )


def git_diff_stat(repo_root: Path, base: str = "main") -> tuple[str, list[str]]:
    files = subprocess.run(
        ["git", "diff", "--name-only", base, "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    changed = [f.strip() for f in files.stdout.splitlines() if f.strip()]
    full_diff = subprocess.run(
        ["git", "diff", base, "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    return full_diff.stdout, changed


def build_pr_body(
    *,
    complaint: str,
    repro_steps: list[dict],
    screenshot_urls: list[str],
    console_errors: list[str],
    network_failures: list[dict],
    failing_selector: Optional[str],
    patch_summary: str,
) -> str:
    """PR body must include screenshot, console error, repro steps (non-negotiable)."""
    shots = "\n".join(f"![repro]({u})" for u in screenshot_urls) or "_No screenshots_"
    steps_md = "\n".join(
        f"{i + 1}. `{s.get('action', '')}` {s.get('selector') or s.get('url') or ''}"
        for i, s in enumerate(repro_steps)
    )
    console = "\n".join(f"- `{e}`" for e in console_errors) or "_None captured_"
    network = "\n".join(
        f"- {n.get('method', '?')} {n.get('url', '?')} → {n.get('status', '?')}"
        for n in network_failures
    ) or "_None captured_"

    return f"""## ShadowPM automated fix

{patch_summary}

### Customer complaint
{complaint}

### Repro steps
{steps_md}

### Failing screenshot
{shots}

### Console errors
{console}

### Network failures
{network}

### Failing selector
`{failing_selector or 'n/a'}`

---
_Automated by ShadowPM Patch Agent_
"""
