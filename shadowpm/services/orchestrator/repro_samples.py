"""Repro plans for OrderFlow (customer_app)."""

from __future__ import annotations

from schemas import ActionStep, ReproPlan
from target_app import SALES_URL, WAREHOUSE_URL, staging_url

# Smoke: sales page loads and create-order form is present (app must be running).
ORDERFLOW_SALES_SMOKE = ReproPlan(
    target_url=SALES_URL,
    steps=[
        ActionStep(action="navigate", url=SALES_URL),
        ActionStep(action="wait", timeout_ms=1500),
        ActionStep(action="assert_visible", selector="h1.page-title", timeout_ms=5000),
        ActionStep(action="assert_visible", selector="#customerName", timeout_ms=5000),
        ActionStep(action="assert_visible", selector='button[type="submit"]', timeout_ms=5000),
        ActionStep(action="screenshot"),
    ],
    expected_failure="Sales page or create-order form failed to load",
)

# Bug repro: create order flow — success toast should appear after submit.
ORDERFLOW_CREATE_ORDER_REPRO = ReproPlan(
    target_url=SALES_URL,
    steps=[
        ActionStep(action="navigate", url=SALES_URL),
        ActionStep(action="wait", timeout_ms=1000),
        ActionStep(action="fill", selector="#customerName", value="ShadowPM Test"),
        ActionStep(action="fill", selector="#customerEmail", value="shadowpm@example.com"),
        ActionStep(
            action="fill",
            selector="#shippingAddress",
            value="123 Test St, San Francisco, CA",
        ),
        ActionStep(action="fill", selector="#sku", value="SKU-TEST-001"),
        ActionStep(action="fill", selector="#quantity", value="2"),
        ActionStep(action="fill", selector="#unitPrice", value="29.99"),
        ActionStep(action="click", selector='button[type="submit"]'),
        ActionStep(action="wait", timeout_ms=2000),
        ActionStep(
            action="assert_visible",
            selector=".alert-success",
            timeout_ms=5000,
        ),
        ActionStep(action="screenshot"),
    ],
    expected_failure="Create order does not show success confirmation",
)

# Warehouse queue visibility
ORDERFLOW_WAREHOUSE_SMOKE = ReproPlan(
    target_url=WAREHOUSE_URL,
    steps=[
        ActionStep(action="navigate", url=WAREHOUSE_URL),
        ActionStep(action="wait", timeout_ms=1500),
        ActionStep(action="assert_visible", selector="h1.page-title", timeout_ms=5000),
        ActionStep(action="screenshot"),
    ],
    expected_failure="Warehouse page failed to load",
)

# Default for run_repro_sample.py
KNOWN_REPRO_PLAN = ORDERFLOW_SALES_SMOKE


def plan_for_staging(base_url: str, plan: ReproPlan) -> ReproPlan:
    """Rewrite navigate URLs to match TARGET_STAGING_URL."""
    base = base_url.rstrip("/")
    steps = []
    for step in plan.steps:
        if step.action == "navigate":
            path = "/sales" if "sales" in (step.url or plan.target_url) else "/warehouse"
            if "warehouse" in (step.url or ""):
                path = "/warehouse"
            elif "sales" in (step.url or ""):
                path = "/sales"
            steps.append(step.model_copy(update={"url": staging_url(path, base=base)}))
        else:
            steps.append(step)
    target = staging_url(
        "/sales" if "sales" in plan.target_url else "/warehouse",
        base=base,
    )
    return plan.model_copy(update={"target_url": target, "steps": steps})
