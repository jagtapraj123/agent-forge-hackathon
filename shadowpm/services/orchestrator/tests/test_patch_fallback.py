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
    apply_repro_fallback,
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
