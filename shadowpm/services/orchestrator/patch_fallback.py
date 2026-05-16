"""Deterministic patch fallback when Qoder CLI makes no file edits."""

from __future__ import annotations

from pathlib import Path
from typing import Any

CREATE_ORDER_FORM = Path("customer_app/src/components/CreateOrderForm.tsx")
WRONG_FETCH = 'fetch("/api/order"'
CORRECT_FETCH = 'fetch("/api/orders"'


def _network_urls(repro_context: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    for item in repro_context.get("network_failures") or []:
        if isinstance(item, dict):
            url = item.get("url")
            if isinstance(url, str):
                urls.append(url)
    return urls


def is_create_order_api_typo(repro_context: dict[str, Any]) -> bool:
    """True when repro shows POST /api/order failing (demo bug)."""
    for item in repro_context.get("network_failures") or []:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url", ""))
        status = item.get("status")
        if "/api/order" in url and "/api/orders" not in url:
            if status in (404, 405, "404", "405", None):
                return True
    return False


def apply_repro_fallback(repo_root: Path, repro_context: dict[str, Any]) -> list[str] | None:
    """
    Apply a minimal fix inferred from repro evidence.

    Returns repo-relative paths written, or None if no rule matched.
    """
    if not is_create_order_api_typo(repro_context):
        return None

    target = repo_root / CREATE_ORDER_FORM
    if not target.is_file():
        return None

    text = target.read_text(encoding="utf-8")
    if WRONG_FETCH not in text:
        return None

    target.write_text(
        text.replace(WRONG_FETCH, CORRECT_FETCH, 1),
        encoding="utf-8",
    )
    return [CREATE_ORDER_FORM.as_posix()]
