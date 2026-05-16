"""Playwright repro executor — runs ReproPlan steps and collects evidence."""

from __future__ import annotations

import logging
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)

from actionbook_client import ActionbookClient
from config import OrchestratorSettings
from schemas import ActionStep, ReproArtifact, ReproPlan


@dataclass
class StepCapture:
    screenshot_png: bytes
    console_errors: list[str] = field(default_factory=list)
    network_failures: list[dict[str, Any]] = field(default_factory=list)
    failing_selector: Optional[str] = None


@dataclass
class ReproRunResult:
    artifact: ReproArtifact
    captures: list[StepCapture]


class ReproRunner:
    """Playwright repro runner with optional Actionbook selector resolution."""

    def __init__(
        self,
        *,
        actionbook: ActionbookClient | None = None,
        settings: OrchestratorSettings | None = None,
        headless: bool | None = None,
    ) -> None:
        self._actionbook = actionbook or ActionbookClient()
        self._settings = settings or OrchestratorSettings()
        if headless is None:
            self._headless = not self._settings.repro_headed
        else:
            self._headless = headless

    async def run(
        self,
        plan: ReproPlan,
        *,
        login_email: Optional[str] = None,
        login_password: Optional[str] = None,
    ) -> ReproRunResult:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is not installed. Run: pip install playwright && playwright install chromium"
            ) from exc

        console_errors: list[str] = []
        network_failures: list[dict[str, Any]] = []
        failing_selector: Optional[str] = None
        captures: list[StepCapture] = []
        current_url = plan.target_url

        async with async_playwright() as playwright:
            launch_opts: dict[str, Any] = {"headless": self._headless}
            if not self._headless and self._settings.repro_slow_mo_ms > 0:
                launch_opts["slow_mo"] = self._settings.repro_slow_mo_ms
            # Prefer system Chrome on macOS — clearer window than bundled headless shell
            if not self._headless and sys.platform == "darwin":
                launch_opts["channel"] = "chrome"
            logger.info(
                "Playwright repro launch headless=%s opts=%s",
                self._headless,
                {k: v for k, v in launch_opts.items() if k != "args"},
            )
            try:
                browser = await playwright.chromium.launch(**launch_opts)
            except Exception:
                if launch_opts.pop("channel", None):
                    logger.warning(
                        "Chrome channel unavailable — falling back to Playwright Chromium"
                    )
                    browser = await playwright.chromium.launch(**launch_opts)
                else:
                    raise
            context = await browser.new_context(
                viewport={"width": 1280, "height": 720},
                ignore_https_errors=True,
            )
            page = await context.new_page()

            def on_console(msg: Any) -> None:
                if msg.type in ("error", "warning"):
                    console_errors.append(f"[{msg.type}] {msg.text}")

            def on_response(resp: Any) -> None:
                if resp.status >= 400:
                    network_failures.append(
                        {
                            "url": resp.url,
                            "status": resp.status,
                            "method": resp.request.method,
                        }
                    )

            page.on("console", on_console)
            page.on("response", on_response)

            if login_email and login_password:
                await self._maybe_login(page, login_email, login_password)

            for index, step in enumerate(plan.steps):
                step_errors_before = len(console_errors)
                selector = await self._actionbook.resolve_selector(
                    step, page_url=current_url
                )
                step_fail = await self._run_step(
                    page, step, selector=selector, settings=self._settings
                )
                if step_fail and failing_selector is None:
                    failing_selector = step_fail

                if step.action == "navigate" and step.url:
                    current_url = step.url

                png = await page.screenshot(full_page=True, type="png")
                captures.append(
                    StepCapture(
                        screenshot_png=png,
                        console_errors=console_errors[step_errors_before:],
                        network_failures=list(network_failures),
                        failing_selector=step_fail,
                    )
                )

            if not self._headless and self._settings.repro_headed_pause_ms > 0:
                logger.info(
                    "Headed repro — leaving window open for %dms",
                    self._settings.repro_headed_pause_ms,
                )
                await page.wait_for_timeout(self._settings.repro_headed_pause_ms)

            await browser.close()

        reproduced = _expected_failure_observed(
            plan.expected_failure,
            console_errors=console_errors,
            network_failures=network_failures,
            failing_selector=failing_selector,
        )

        artifact = ReproArtifact(
            success=reproduced,
            screenshots=[],  # filled by repro agent with local screenshot refs
            console_errors=console_errors,
            network_failures=network_failures,
            failing_selector=failing_selector,
        )
        return ReproRunResult(artifact=artifact, captures=captures)

    async def _run_step(
        self,
        page: Any,
        step: ActionStep,
        *,
        selector: Optional[str],
        settings: OrchestratorSettings,
    ) -> Optional[str]:
        timeout = step.timeout_ms
        sel = selector or step.selector

        try:
            if step.action == "navigate":
                url = step.url or settings.target_staging_url
                await page.goto(url, wait_until="domcontentloaded", timeout=timeout)
            elif step.action == "click":
                if not sel:
                    raise ValueError("click step requires selector")
                await page.click(sel, timeout=timeout)
            elif step.action == "fill":
                if not sel:
                    raise ValueError("fill step requires selector")
                await page.fill(sel, step.value or "", timeout=timeout)
            elif step.action == "select":
                if not sel:
                    raise ValueError("select step requires selector")
                await page.select_option(sel, step.value or "", timeout=timeout)
            elif step.action == "wait":
                await page.wait_for_timeout(min(step.timeout_ms, 30_000))
            elif step.action == "assert_text":
                if not sel:
                    raise ValueError("assert_text requires selector")
                text = await page.inner_text(sel, timeout=timeout)
                if step.value and step.value not in text:
                    return sel
            elif step.action == "assert_visible":
                if not sel:
                    raise ValueError("assert_visible requires selector")
                await page.wait_for_selector(
                    sel, state="visible", timeout=timeout
                )
            elif step.action == "screenshot":
                pass  # captured after each step in run()
            return None
        except Exception as exc:
            return sel or step.selector or str(exc)

    async def _maybe_login(
        self, page: Any, email: str, password: str
    ) -> None:
        """Best-effort staging login when standard fields are present."""
        for email_sel in ('input[type="email"]', "#email", 'input[name="email"]'):
            if await page.locator(email_sel).count() > 0:
                await page.fill(email_sel, email)
                break
        for pass_sel in ('input[type="password"]', "#password", 'input[name="password"]'):
            if await page.locator(pass_sel).count() > 0:
                await page.fill(pass_sel, password)
                break
        for btn in ('button[type="submit"]', 'button:has-text("Sign in")', 'button:has-text("Log in")'):
            if await page.locator(btn).count() > 0:
                await page.click(btn)
                await page.wait_for_load_state("networkidle", timeout=30_000)
                break


def _expected_failure_observed(
    expected_failure: str,
    *,
    console_errors: list[str],
    network_failures: list[dict[str, Any]],
    failing_selector: Optional[str],
) -> bool:
    expected = expected_failure.lower()

    if failing_selector and any(
        k in expected for k in ("element", "selector", "missing", "not found", "dom")
    ):
        return True

    if network_failures and any(
        k in expected for k in ("500", "network", "http", "checkout", "server")
    ):
        return True

    if console_errors:
        joined = " ".join(console_errors).lower()
        tokens = re.findall(r"[a-z][a-z0-9_]+", expected)
        if any(t in joined for t in tokens if len(t) > 3):
            return True
        if any(k in expected for k in ("error", "typeerror", "undefined", "exception")):
            return True

    return bool(failing_selector or console_errors or network_failures)
