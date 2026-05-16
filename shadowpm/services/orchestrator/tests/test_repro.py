"""Repro runner and agent tests."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from agents.repro import repro_ticket  # noqa: E402
from repro_runner import ReproRunResult, StepCapture, _expected_failure_observed  # noqa: E402
from repro_samples import KNOWN_REPRO_PLAN  # noqa: E402
from schemas import ReproArtifact, Ticket  # noqa: E402


def test_expected_failure_dom_missing():
    assert _expected_failure_observed(
        "Required element missing from DOM",
        console_errors=[],
        network_failures=[],
        failing_selector="#missing-btn",
    )


def test_expected_failure_console():
    assert _expected_failure_observed(
        "TypeError: x is undefined",
        console_errors=["[error] TypeError: x is undefined"],
        network_failures=[],
        failing_selector=None,
    )


@pytest.mark.asyncio
async def test_repro_ticket_success_with_mock_runner():
    ticket = Ticket(
        source="slack",
        raw_text="bug",
        author_id="u1",
        classification="bug",
        status="triaged",
        repro_plan=KNOWN_REPRO_PLAN,
    )

    mock_runner = MagicMock()
    mock_runner.run = AsyncMock(
        return_value=ReproRunResult(
            artifact=ReproArtifact(
                success=True,
                console_errors=[],
                failing_selector="#x",
            ),
            captures=[
                StepCapture(screenshot_png=b"\x89PNG\r\n\x1a\n"),
            ],
        )
    )

    memory = MagicMock()
    memory.store_repro_screenshot = AsyncMock(return_value="obj_0")
    memory.save = AsyncMock(side_effect=lambda t: t)
    memory.mark_failed = AsyncMock(side_effect=lambda t, r: t)

    result = await repro_ticket(ticket, memory, runner=mock_runner)

    assert result.status == "reproduced"
    assert result.repro_artifact is not None
    assert result.repro_artifact.success is True
    assert result.repro_artifact.screenshots == ["obj_0"]


@pytest.mark.asyncio
async def test_repro_ticket_fails_after_two_attempts():
    ticket = Ticket(
        source="slack",
        raw_text="bug",
        author_id="u1",
        classification="bug",
        status="triaged",
        repro_plan=KNOWN_REPRO_PLAN,
        repro_attempts=1,
    )

    mock_runner = MagicMock()
    mock_runner.run = AsyncMock(
        return_value=ReproRunResult(
            artifact=ReproArtifact(success=False),
            captures=[StepCapture(screenshot_png=b"png")],
        )
    )

    memory = MagicMock()
    memory.store_repro_screenshot = AsyncMock(return_value="obj_0")
    memory.save = AsyncMock(side_effect=lambda t: t)

    result = await repro_ticket(ticket, memory, runner=mock_runner)

    assert result.status == "failed"
    assert "2 attempts" in (result.failure_reason or "")


@pytest.mark.asyncio
async def test_known_repro_plan_playwright():
    """Integration: OrderFlow /sales (skip if app or chromium unavailable)."""
    pytest.importorskip("playwright")
    import httpx
    from playwright.async_api import async_playwright
    from repro_runner import ReproRunner
    from target_app import DEFAULT_STAGING_URL

    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            await client.get(f"{DEFAULT_STAGING_URL}/sales")
    except Exception:
        pytest.skip("OrderFlow not running — cd customer_app && npm run dev")

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            await browser.close()
    except Exception:
        pytest.skip("Chromium not installed — run: playwright install chromium")

    runner = ReproRunner(headless=True)
    runner._actionbook.resolve_selector = AsyncMock(
        side_effect=lambda step, page_url: step.selector
    )
    result = await runner.run(KNOWN_REPRO_PLAN)

    assert len(result.captures) >= 2
    assert result.artifact.failing_selector not in ("#customerName", "h1.page-title")
