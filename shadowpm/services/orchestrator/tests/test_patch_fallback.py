"""Repro-driven patch fallback tests."""

import sys
from pathlib import Path

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from patch_fallback import (  # noqa: E402
    CORRECT_FETCH,
    WRONG_FETCH,
    apply_create_order_api_fix,
    apply_repro_fallback,
    customer_app_create_order_api_fixed,
    customer_app_has_create_order_api_bug,
    ensure_customer_app_bug_fixed,
    is_create_order_api_typo,
)


def test_detects_api_order_typo_from_network():
    ctx = {
        "network_failures": [
            {"url": "http://localhost:3000/api/order", "status": 404, "method": "POST"}
        ]
    }
    assert is_create_order_api_typo(ctx) is True


def test_apply_fallback_fixes_create_order_form(tmp_path):
    repo = tmp_path / "repo"
    form = repo / "customer_app" / "src" / "components" / "CreateOrderForm.tsx"
    form.parent.mkdir(parents=True)
    form.write_text(f'const x = {WRONG_FETCH}, {{}});\n', encoding="utf-8")

    ctx = {
        "network_failures": [
            {"url": "http://localhost:3000/api/order", "status": 404, "method": "POST"}
        ]
    }
    written = apply_repro_fallback(repo, ctx)
    assert written == ["customer_app/src/components/CreateOrderForm.tsx"]
    assert CORRECT_FETCH in form.read_text(encoding="utf-8")
    assert WRONG_FETCH not in form.read_text(encoding="utf-8")


def test_apply_create_order_api_fix_is_idempotent(tmp_path):
    repo = tmp_path / "repo"
    form = repo / "customer_app" / "src" / "components" / "CreateOrderForm.tsx"
    form.parent.mkdir(parents=True)
    form.write_text(f'{CORRECT_FETCH}, {{}});\n', encoding="utf-8")

    assert apply_create_order_api_fix(repo) is None
    assert customer_app_create_order_api_fixed(repo)
    assert '"/api/orderss"' not in form.read_text(encoding="utf-8")


def test_ensure_customer_app_bug_fixed_writes_when_typo_present(tmp_path):
    repo = tmp_path / "repo"
    form = repo / "customer_app" / "src" / "components" / "CreateOrderForm.tsx"
    form.parent.mkdir(parents=True)
    form.write_text(f'{WRONG_FETCH}, {{}});\n', encoding="utf-8")

    written, summary = ensure_customer_app_bug_fixed(repo, complaint="create order broken")
    assert written == ["customer_app/src/components/CreateOrderForm.tsx"]
    assert "Hardcoded" in summary
    assert customer_app_create_order_api_fixed(repo)


def test_ensure_customer_app_bug_fixed_without_complaint_still_fixes_bug(tmp_path):
    repo = tmp_path / "repo"
    form = repo / "customer_app" / "src" / "components" / "CreateOrderForm.tsx"
    form.parent.mkdir(parents=True)
    form.write_text(f'{WRONG_FETCH}, {{}});\n', encoding="utf-8")

    written, _ = ensure_customer_app_bug_fixed(repo)
    assert written
    assert customer_app_has_create_order_api_bug(repo) is False
