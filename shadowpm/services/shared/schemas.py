"""ShadowPM domain models — shared across orchestrator, ingestion, and dashboard."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional, Self
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Actionbook-compatible repro steps
# ---------------------------------------------------------------------------


class ActionStep(BaseModel):
    """Single browser action for Actionbook + Playwright."""

    action: Literal[
        "navigate",
        "click",
        "fill",
        "select",
        "wait",
        "assert_text",
        "assert_visible",
        "screenshot",
    ]
    selector: Optional[str] = None
    value: Optional[str] = None
    url: Optional[str] = None
    timeout_ms: int = Field(default=30_000, ge=1)

    def to_actionbook_dict(self) -> dict[str, Any]:
        """Serialize for Actionbook API (drops None fields)."""
        return self.model_dump(exclude_none=True)


class ReproPlan(BaseModel):
    target_url: str
    steps: list[ActionStep]
    expected_failure: str


class ReproArtifact(BaseModel):
    success: bool
    screenshots: list[str] = Field(default_factory=list)
    console_errors: list[str] = Field(default_factory=list)
    network_failures: list[dict[str, Any]] = Field(default_factory=list)
    failing_selector: Optional[str] = None


class Patch(BaseModel):
    pr_url: str
    branch: str
    files_changed: list[str]
    diff: str
    tests_passed: bool


# ---------------------------------------------------------------------------
# Ticket — pipeline state carrier
# ---------------------------------------------------------------------------

TicketStatus = Literal[
    "new",
    "triaged",
    "reproduced",
    "patched",
    "deployed",
    "failed",
]

TicketSource = Literal["discord", "slack", "forum"]
TicketClassification = Literal["bug", "feature", "noise"]


class TriageLLMOutput(BaseModel):
    """Structured triage response from GLM-5.1."""

    classification: TicketClassification
    repro_plan: Optional[ReproPlan] = None
    summary: str = ""


class Ticket(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    source: TicketSource
    raw_text: str
    author_id: str

    # Source thread metadata (Deploy Agent posts back here)
    source_channel_id: Optional[str] = None
    source_thread_id: Optional[str] = None
    source_message_id: Optional[str] = None

    classification: Optional[TicketClassification] = None
    repro_plan: Optional[ReproPlan] = None
    repro_artifact: Optional[ReproArtifact] = None
    patch: Optional[Patch] = None
    deploy_url: Optional[str] = None
    status: TicketStatus = "new"

    # Triage dedupe (embedding similarity vs last 50 tickets)
    dedupe_similar_to: Optional[UUID] = None
    embedding: Optional[list[float]] = Field(default=None, repr=False)

    # Repro hard rule: max 2 attempts, then status=failed
    repro_attempts: int = Field(default=0, ge=0, le=2)
    failure_reason: Optional[str] = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @model_validator(mode="after")
    def patch_requires_successful_repro(self) -> Self:
        if self.patch is not None and (
            self.repro_artifact is None or not self.repro_artifact.success
        ):
            raise ValueError(
                "Patch cannot be set without a successful ReproArtifact"
            )
        return self

    def can_patch(self) -> bool:
        return (
            self.repro_artifact is not None
            and self.repro_artifact.success
            and self.patch is None
        )

    def can_repro(self) -> bool:
        return (
            self.repro_plan is not None
            and self.classification == "bug"
            and self.repro_attempts < 2
        )

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)
