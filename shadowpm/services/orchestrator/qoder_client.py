"""Qoder Expert Panel — patch planning via TokenRouter (Qwen3-Coder).

Qoder's IDE Experts Mode is simulated as parallel specialist prompts until a
programmatic Qoder agent API is available for headless use.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_SHARED = Path(__file__).resolve().parents[1] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from llm import TokenRouterClient  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402


class FileEdit(BaseModel):
    path: str = Field(description="Repo-relative path, e.g. customer_app/src/...")
    content: str = Field(description="Full new file contents")


class PatchPlan(BaseModel):
    summary: str
    files: list[FileEdit]
    test_command: str = "npm run build"
    cwd: str = "customer_app"


EXPERT_ROLES = (
    ("backend", "Backend Expert: APIs, Prisma, server logic."),
    ("frontend", "Frontend Expert: React/Next.js components and UX."),
    ("qa", "QA Expert: edge cases, regression risks, test plan."),
)


async def expert_panel_patch_plan(
    *,
    complaint: str,
    repro_context: dict[str, Any],
    repo_tree: str,
    file_snippets: dict[str, str],
    llm: TokenRouterClient | None = None,
) -> PatchPlan:
    llm = llm or TokenRouterClient()
    snippets_text = "\n\n".join(
        f"### {path}\n```\n{body[:8000]}\n```" for path, body in file_snippets.items()
    )

    if llm.configured:
        reviews: list[str] = []
        for role, persona in EXPERT_ROLES:
            review = await llm.complete(
                model="qwen3-coder",
                messages=[
                    {"role": "system", "content": f"You are the {persona}"},
                    {
                        "role": "user",
                        "content": (
                            f"Complaint:\n{complaint}\n\n"
                            f"Repro evidence:\n{json.dumps(repro_context, indent=2)}\n\n"
                            f"Relevant files:\n{snippets_text}\n\n"
                            "Reply with a short bullet list of recommended code changes."
                        ),
                    },
                ],
                temperature=0.2,
            )
            reviews.append(f"## {role}\n{review}")

        merged = await llm.complete_json(
            model="qwen3-coder",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are the Team Lead merging expert reviews into a concrete patch. "
                        "Output JSON: {summary, files:[{path, content}], test_command, cwd}. "
                        "Paths must be repo-relative under customer_app/."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Complaint:\n{complaint}\n\n"
                        f"Expert reviews:\n{''.join(reviews)}\n\n"
                        f"Repo tree (excerpt):\n{repo_tree[:4000]}"
                    ),
                },
            ],
            response_model=PatchPlan,
        )
        return merged

    return _mock_patch_plan(repro_context)


def _mock_patch_plan(repro_context: dict[str, Any]) -> PatchPlan:
    """Offline plan — append a tracked-issues note to README only."""
    readme = Path(__file__).resolve().parents[3] / "customer_app" / "README.md"
    body = readme.read_text() if readme.exists() else "# OrderFlow\n"
    note = "- ShadowPM: reproduction captured (see ticket evidence).\n"
    if note not in body:
        body = body.rstrip() + "\n\n## Known issues\n\n" + note
    return PatchPlan(
        summary="Document triaged issue in README (mock Expert Panel)",
        files=[FileEdit(path="customer_app/README.md", content=body)],
    )
