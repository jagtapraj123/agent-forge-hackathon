"""Schema smoke tests — run before step 2."""

import pytest
from pydantic import ValidationError

from schemas import ActionStep, Patch, ReproArtifact, ReproPlan, Ticket


def test_ticket_lifecycle_fields():
    ticket = Ticket(
        source="discord",
        raw_text="Login button does nothing",
        author_id="user_123",
        source_channel_id="ch_1",
        source_thread_id="th_1",
    )
    assert ticket.status == "new"
    assert ticket.repro_attempts == 0
    assert ticket.can_repro() is False


def test_repro_plan_with_typed_steps():
    plan = ReproPlan(
        target_url="https://staging.example.com",
        steps=[
            ActionStep(action="navigate", url="https://staging.example.com/login"),
            ActionStep(action="fill", selector="#email", value="test@example.com"),
            ActionStep(action="click", selector="button[type=submit]"),
        ],
        expected_failure="Login form submits but session cookie is never set",
    )
    assert len(plan.steps) == 3
    assert plan.steps[0].to_actionbook_dict()["action"] == "navigate"


def test_patch_blocked_without_repro():
    artifact = ReproArtifact(success=True, console_errors=["TypeError: x is undefined"])
    patch = Patch(
        pr_url="https://github.com/org/repo/pull/1",
        branch="fix/login",
        files_changed=["src/auth.ts"],
        diff="--- a/src/auth.ts\n+++ b/src/auth.ts",
        tests_passed=True,
    )
    Ticket(
        source="slack",
        raw_text="bug",
        author_id="u1",
        repro_artifact=artifact,
        patch=patch,
        status="patched",
    )

    with pytest.raises(ValidationError, match="successful ReproArtifact"):
        Ticket(
            source="slack",
            raw_text="bug",
            author_id="u1",
            patch=patch,
            status="patched",
        )


def test_can_patch_guard():
    ticket = Ticket(source="forum", raw_text="crash", author_id="u2")
    assert ticket.can_patch() is False

    ticket.repro_artifact = ReproArtifact(success=True)
    assert ticket.can_patch() is True
