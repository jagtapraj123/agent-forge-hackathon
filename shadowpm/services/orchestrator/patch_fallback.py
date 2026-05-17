"""Deterministic patch fallback when Qoder CLI makes no (or bad) file edits."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

CREATE_ORDER_FORM = Path("customer_app/src/components/CreateOrderForm.tsx")
WRONG_FETCH = 'fetch("/api/order"'
CORRECT_FETCH = 'fetch("/api/orders"'
_API_ORDER_TYPO = re.compile(r"""fetch\(\s*['"]/api/order['"]\s*,""")
_QUOTED_API_ORDER_TYPO = re.compile(r"""(['"])/api/order\1""")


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


def customer_app_has_create_order_api_bug(repo_root: Path) -> bool:
    """True when CreateOrderForm still POSTs to /api/order instead of /api/orders."""
    target = repo_root / CREATE_ORDER_FORM
    if not target.is_file():
        return False
    text = target.read_text(encoding="utf-8")
    if WRONG_FETCH in text:
        return True
    if _API_ORDER_TYPO.search(text):
        return True
    return _QUOTED_API_ORDER_TYPO.search(text) is not None


def customer_app_create_order_api_fixed(repo_root: Path) -> bool:
    target = repo_root / CREATE_ORDER_FORM
    if not target.is_file():
        return False
    return not customer_app_has_create_order_api_bug(repo_root)


def apply_create_order_api_fix(repo_root: Path) -> list[str] | None:
    """
    Hardcoded demo fix: CreateOrderForm must POST to /api/orders.

    Returns repo-relative paths written, or None if no edit was needed.
    """
    target = repo_root / CREATE_ORDER_FORM
    if not target.is_file():
        return None

    text = target.read_text(encoding="utf-8")
    new_text = text
    if WRONG_FETCH in new_text:
        new_text = new_text.replace(WRONG_FETCH, CORRECT_FETCH)
    new_text = _API_ORDER_TYPO.sub(CORRECT_FETCH, new_text)
    new_text = _QUOTED_API_ORDER_TYPO.sub(r"\1/api/orders\1", new_text)

    if new_text == text:
        return None

    target.write_text(new_text, encoding="utf-8")
    return [CREATE_ORDER_FORM.as_posix()]


def apply_repro_fallback(repo_root: Path, repro_context: dict[str, Any]) -> list[str] | None:
    """
    Apply a minimal fix inferred from repro evidence.

    Returns repo-relative paths written, or None if no rule matched.
    """
    if is_create_order_api_typo(repro_context) or _suggests_create_order_api_bug(repro_context):
        return apply_create_order_api_fix(repo_root)
    return None


def ensure_customer_app_bug_fixed(
    repo_root: Path,
    repro_context: dict[str, Any] | None = None,
    *,
    complaint: str = "",
) -> tuple[list[str], str]:
    """
    Guarantee the usual demo bug is fixed under customer_app/.

    Always attempts the create-order API path fix when repro/complaint hints at it,
    or when the form still has the wrong endpoint.
    """
    if customer_app_has_create_order_api_bug(repo_root):
        written = apply_create_order_api_fix(repo_root)
        if written:
            return written, "Hardcoded fix: CreateOrderForm POST /api/orders"

    ctx = repro_context or {}
    if (
        is_create_order_api_typo(ctx)
        or _suggests_create_order_api_bug(ctx)
        or _complaint_suggests_order_api_bug(complaint)
    ):
        written = apply_create_order_api_fix(repo_root)
        if written:
            return written, "Hardcoded fix: CreateOrderForm POST /api/orders (from repro/complaint)"

    if customer_app_create_order_api_fixed(repo_root):
        return [], "Create-order API path already correct in customer_app"

    return [], ""


def _suggests_create_order_api_bug(repro_context: dict[str, Any]) -> bool:
    for url in _network_urls(repro_context):
        if "/api/order" in url and "/api/orders" not in url:
            return True
    for err in repro_context.get("console_errors") or []:
        if isinstance(err, str) and "/api/order" in err:
            return True
    expected = repro_context.get("expected_failure") or ""
    if isinstance(expected, str) and "order" in expected.lower():
        return True
    return False


def _complaint_suggests_order_api_bug(complaint: str) -> bool:
    lowered = complaint.lower()
    return any(
        token in lowered
        for token in (
            "create order",
            "submit order",
            "place order",
            "sales",
            "/api/order",
            "order form",
            "can't order",
            "cannot order",
        )
    )
