"""Actionbook API client — resolve steps to verified DOM selectors."""

from __future__ import annotations

import re
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from schemas import ActionStep


class ActionbookSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", populate_by_name=True
    )

    actionbook_api_key: str = Field(default="", validation_alias="ACTIONBOOK_API_KEY")
    actionbook_api_url: str = Field(
        default="https://api.actionbook.dev",
        validation_alias="ACTIONBOOK_API_URL",
    )


class ActionbookClient:
    """Wraps Actionbook REST API (legacy JSON + text search)."""

    def __init__(self, settings: ActionbookSettings | None = None) -> None:
        self._settings = settings or ActionbookSettings()

    @property
    def configured(self) -> bool:
        return bool(self._settings.actionbook_api_key)

    def _headers(self, *, json: bool = True) -> dict[str, str]:
        headers: dict[str, str] = {"X-API-Key": self._settings.actionbook_api_key}
        if json:
            headers["Accept"] = "application/json"
        else:
            headers["Accept"] = "text/plain"
        return headers

    async def search_actions_legacy(
        self,
        query: str,
        *,
        domain: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        base = self._settings.actionbook_api_url.rstrip("/")
        params: dict[str, str] = {"q": query, "limit": str(limit)}
        if domain:
            params["sourceIds"] = domain

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{base}/api/actions/search",
                params=params,
                headers=self._headers(),
            )
            if response.status_code >= 400:
                return []
            data = response.json()
            if isinstance(data, list):
                return data
            return data.get("results") or data.get("actions") or []

    async def get_action_by_id(self, action_id: str) -> Optional[dict[str, Any]]:
        base = self._settings.actionbook_api_url.rstrip("/")
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{base}/api/actions",
                params={"id": action_id},
                headers=self._headers(),
            )
            if response.status_code >= 400:
                return None
            return response.json()

    async def resolve_selector(
        self,
        step: ActionStep,
        *,
        page_url: str,
    ) -> Optional[str]:
        """
        Return a Playwright-ready selector for this step.

        Uses step.selector when present; otherwise queries Actionbook.
        """
        if step.selector and not step.selector.startswith("site/"):
            return step.selector

        action_id = step.selector if step.selector and step.selector.startswith("site/") else None
        if action_id:
            action = await self.get_action_by_id(action_id)
            if action:
                return _pick_selector(action)

        query = _step_search_query(step)
        if not query:
            return step.selector

        domain = urlparse(page_url).netloc
        results = await self.search_actions_legacy(query, domain=domain)
        for item in results:
            sel = _pick_selector(item)
            if sel:
                return sel
        return step.selector

    async def search_actions_text(self, query: str, *, url: Optional[str] = None) -> str:
        base = self._settings.actionbook_api_url.rstrip("/")
        params: dict[str, str] = {"query": query}
        if url:
            params["url"] = url
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{base}/api/search_actions",
                params=params,
                headers=self._headers(json=False),
            )
            response.raise_for_status()
            return response.text


def _pick_selector(action: dict[str, Any]) -> Optional[str]:
    selectors = action.get("selectors") or action.get("element", {}).get("selectors") or {}
    if isinstance(selectors, dict):
        for key in ("css", "dataTestId", "ariaLabel", "xpath"):
            val = selectors.get(key)
            if val:
                if key == "dataTestId":
                    return f'[data-testid="{val}"]'
                if key == "ariaLabel":
                    return f'[aria-label="{val}"]'
                return str(val)
    return action.get("selector")


def _step_search_query(step: ActionStep) -> str:
    if step.value:
        return f"{step.action} {step.value}"
    return step.action


_CSS_SELECTOR_RE = re.compile(r"^[#.\[]|^[\w-]+$")


def is_css_selector(selector: str) -> bool:
    return bool(_CSS_SELECTOR_RE.match(selector.strip()))
