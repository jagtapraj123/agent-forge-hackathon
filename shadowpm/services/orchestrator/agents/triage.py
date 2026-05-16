"""Triage Agent — classify complaints, build repro plans, dedupe (GLM-5.1)."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from typing import Optional
from uuid import UUID

# Shared package on path
_SHARED = Path(__file__).resolve().parents[2] / "shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from agentfield import Agent  # noqa: E402
from config import OrchestratorSettings  # noqa: E402
from target_app import staging_url  # noqa: E402
from llm import TokenRouterClient  # noqa: E402
from memory import TicketMemory  # noqa: E402
from schemas import (  # noqa: E402
    ActionStep,
    ReproPlan,
    Ticket,
    TicketClassification,
    TriageLLMOutput,
)

# AgentField orchestrator node (wired into pipeline at step 7)
agent = Agent(
    node_id="shadowpm-triage",
    agentfield_server=OrchestratorSettings().agentfield_server,
    dev_mode=True,
)

DEDUPE_LIMIT = 50

TRIAGE_SYSTEM = """You are ShadowPM's triage agent for a SaaS product support pipeline.
Classify each customer complaint into exactly one category:
- bug: broken behavior, errors, regressions, data loss — needs engineering repro
- feature: enhancement requests, not broken functionality
- noise: spam, greetings, gibberish, off-topic chatter

For "bug" only, output a repro_plan for **OrderFlow** (customer_app):
- target_url: {sales_url} for sales/order issues, {warehouse_url} for warehouse/status issues
- steps: Actionbook-compatible browser steps using IDs: #customerName, #customerEmail, #sku, #quantity, #unitPrice, button[type="submit"], .alert-success
- expected_failure: what should go wrong when the bug manifests

For "feature" or "noise", set repro_plan to null.

Respond with JSON only matching the schema."""


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def mock_classify(raw_text: str, staging_base: str) -> TriageLLMOutput:
    """Offline classifier for tests when TokenRouter is unavailable."""
    text = raw_text.lower()

    noise_patterns = [
        r"^hey everyone",
        r"great weekend",
        r"crypto channel",
        r"discord\.gg/",
        r"^asdf",
        r"^hi\b",
        r"^hello\b",
    ]
    if any(re.search(p, text) for p in noise_patterns) or len(text.strip()) < 12:
        return TriageLLMOutput(classification="noise", summary="Off-topic or spam")

    feature_patterns = [
        "feature request",
        "would love",
        "would be nice",
        "add a dark mode",
        "export",
        "please add",
    ]
    if any(p in text for p in feature_patterns):
        return TriageLLMOutput(
            classification="feature",
            summary="Product enhancement request",
        )

    sales_url = staging_base.rstrip("/") + "/sales"
    repro_plan = _orderflow_repro_plan(text, sales_url)
    return TriageLLMOutput(
        classification="bug",
        repro_plan=repro_plan,
        summary="Actionable defect report",
    )


def _orderflow_repro_plan(text: str, sales_url: str) -> ReproPlan:
    """Build OrderFlow-specific repro steps from complaint keywords."""
    text_l = text.lower()
    steps = [
        ActionStep(action="navigate", url=sales_url),
        ActionStep(action="wait", timeout_ms=1000),
    ]
    if any(k in text_l for k in ("warehouse", "packed", "shipped", "status")):
        wh_url = sales_url.replace("/sales", "/warehouse")
        steps = [
            ActionStep(action="navigate", url=wh_url),
            ActionStep(action="wait", timeout_ms=1000),
        ]
        return ReproPlan(
            target_url=wh_url,
            steps=steps + [ActionStep(action="screenshot")],
            expected_failure=_infer_expected_failure(text),
        )

    if any(k in text_l for k in ("create", "order", "submit", "checkout", "500")):
        steps.extend(
            [
                ActionStep(action="fill", selector="#customerName", value="Test User"),
                ActionStep(
                    action="fill", selector="#customerEmail", value="test@example.com"
                ),
                ActionStep(
                    action="fill",
                    selector="#shippingAddress",
                    value="1 Test Lane",
                ),
                ActionStep(action="fill", selector="#sku", value="SKU-1"),
                ActionStep(action="fill", selector="#quantity", value="1"),
                ActionStep(action="fill", selector="#unitPrice", value="10"),
                ActionStep(action="click", selector='button[type="submit"]'),
                ActionStep(action="wait", timeout_ms=2000),
            ]
        )

    steps.append(ActionStep(action="screenshot"))
    return ReproPlan(
        target_url=sales_url,
        steps=steps,
        expected_failure=_infer_expected_failure(text),
    )


def _infer_expected_failure(text: str) -> str:
    if "500" in text:
        return "Server returns HTTP 500 during the flow"
    if "login" in text or "password" in text or "sign in" in text:
        return "Authentication does not complete; session not established"
    if "save" in text or "persist" in text:
        return "Changes are not persisted after save"
    if "mobile" in text or "iphone" in text:
        return "Layout breaks on mobile viewport; primary action unreachable"
    if "checkout" in text or "pay" in text or "create order" in text:
        return "Order is not created; success confirmation missing"
    if "warehouse" in text or "status" in text:
        return "Warehouse status update fails or wrong transition"
    return "Reported broken behavior occurs during reproduction"


async def classify_complaint(
    ticket: Ticket,
    *,
    llm: TokenRouterClient | None = None,
    settings: OrchestratorSettings | None = None,
) -> TriageLLMOutput:
    settings = settings or OrchestratorSettings()
    llm = llm or TokenRouterClient()

    if llm.configured:
        base = settings.target_staging_url.rstrip("/")
        user_prompt = (
            f"OrderFlow staging base URL: {base}\n"
            f"Sales page: {staging_url('/sales', base=base)}\n"
            f"Warehouse page: {staging_url('/warehouse', base=base)}\n\n"
            f"Source: {ticket.source}\n"
            f"Complaint:\n{ticket.raw_text}"
        )
        return await llm.complete_json(
            model="glm-5.1",
            messages=[
                {"role": "system", "content": TRIAGE_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
            response_model=TriageLLMOutput,
        )

    return mock_classify(ticket.raw_text, settings.target_staging_url)


async def find_duplicate(
    embedding: list[float],
    recent: list[Ticket],
    *,
    threshold: float,
) -> Optional[UUID]:
    """Match only in-flight triaged tickets — not failed or completed pipeline runs."""
    best_id: Optional[UUID] = None
    best_score = threshold
    for other in recent:
        if other.status != "triaged" or other.embedding is None:
            continue
        score = cosine_similarity(embedding, other.embedding)
        if score >= best_score:
            best_score = score
            best_id = other.id
    return best_id


async def triage_ticket(
    ticket: Ticket,
    memory: TicketMemory,
    *,
    llm: TokenRouterClient | None = None,
    settings: OrchestratorSettings | None = None,
    persist: bool = True,
) -> Optional[Ticket]:
    """
    Run triage on a ticket.

    Returns the updated ticket if it proceeds as a bug, or None if dropped
    (noise/feature/duplicate).
    """
    settings = settings or OrchestratorSettings()
    llm = llm or TokenRouterClient()

    if persist and ticket.status == "new":
        ticket = await memory.create(ticket)

    # Embedding + dedupe against last 50 tickets
    if ticket.embedding is None:
        if llm.configured:
            ticket.embedding = await llm.embed(ticket.raw_text)
        else:
            ticket.embedding = _mock_embedding(ticket.raw_text)

    if settings.triage_dedupe_enabled:
        recent = await memory.list_recent(limit=DEDUPE_LIMIT)
        recent = [t for t in recent if t.id != ticket.id]
        duplicate_of = await find_duplicate(
            ticket.embedding,
            recent,
            threshold=settings.triage_dedupe_threshold,
        )
    else:
        duplicate_of = None

    if duplicate_of is not None:
        ticket.dedupe_similar_to = duplicate_of
        ticket.status = "failed"
        ticket.failure_reason = f"Duplicate of ticket {duplicate_of}"
        return await memory.save(ticket) if persist else ticket

    result = await classify_complaint(ticket, llm=llm, settings=settings)
    ticket.classification = result.classification

    if result.classification in ("noise", "feature"):
        ticket.status = "failed"
        ticket.failure_reason = f"Dropped: {result.classification}"
        return await memory.save(ticket) if persist else ticket

    if result.repro_plan is None:
        ticket.status = "failed"
        ticket.failure_reason = "Bug classification missing repro_plan"
        return await memory.save(ticket) if persist else ticket

    ticket.repro_plan = result.repro_plan
    if not ticket.repro_plan.target_url:
        ticket.repro_plan.target_url = settings.target_staging_url
    ticket.status = "triaged"
    return await memory.save(ticket) if persist else ticket


def _mock_embedding(text: str) -> list[float]:
    """Deterministic pseudo-embedding for offline dedupe tests."""
    vec = [0.0] * 64
    for i, ch in enumerate(text.lower()[:256]):
        vec[i % 64] += (ord(ch) % 31) / 31.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


@agent.reasoner()
async def triage(ticket_id: str) -> dict:
    """AgentField entrypoint — triage one ticket by ID."""
    memory = TicketMemory()
    ticket = await memory.get(UUID(ticket_id))
    if ticket is None:
        return {"ok": False, "error": "ticket_not_found"}

    result = await triage_ticket(ticket, memory)
    if result is None:
        return {"ok": True, "dropped": True}
    return {
        "ok": True,
        "ticket_id": str(result.id),
        "status": result.status,
        "classification": result.classification,
        "dedupe_similar_to": str(result.dedupe_similar_to)
        if result.dedupe_similar_to
        else None,
    }
