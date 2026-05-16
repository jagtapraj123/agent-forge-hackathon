"""Triage agent unit tests (mock LLM, in-memory memory)."""

import sys
from pathlib import Path

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from agents.triage import (  # noqa: E402
    cosine_similarity,
    find_duplicate,
    mock_classify,
    triage_ticket,
)
from config import OrchestratorSettings  # noqa: E402
from llm import TokenRouterClient, TokenRouterSettings  # noqa: E402
from samples import SAMPLE_COMPLAINTS, sample_to_ticket  # noqa: E402


class FakeMemory:
    def __init__(self) -> None:
        self.tickets = []

    async def create(self, ticket):
        self.tickets.append(ticket)
        return ticket

    async def save(self, ticket):
        return ticket

    async def list_recent(self, limit: int = 50):
        return self.tickets[-limit:]


@pytest.mark.asyncio
async def test_mock_classify_all_samples():
    staging = "https://staging.test"
    for sample in SAMPLE_COMPLAINTS:
        out = mock_classify(sample.raw_text, staging)
        assert out.classification == sample.expected, (
            f"{sample.id}: expected {sample.expected}, got {out.classification}"
        )
        if sample.expected == "bug":
            assert out.repro_plan is not None
        else:
            assert out.repro_plan is None


@pytest.mark.asyncio
async def test_triage_drops_noise():
    memory = FakeMemory()
    ticket = sample_to_ticket(SAMPLE_COMPLAINTS[3])  # noise
    llm = TokenRouterClient(TokenRouterSettings(tokenrouter_api_key=""))
    result = await triage_ticket(ticket, memory, llm=llm, persist=False)
    assert result is not None
    assert result.classification == "noise"
    assert result.status == "failed"


@pytest.mark.asyncio
async def test_triage_triages_bug():
    memory = FakeMemory()
    ticket = sample_to_ticket(SAMPLE_COMPLAINTS[0])
    llm = TokenRouterClient(TokenRouterSettings(tokenrouter_api_key=""))
    result = await triage_ticket(ticket, memory, llm=llm, persist=False)
    assert result.classification == "bug"
    assert result.status == "triaged"
    assert result.repro_plan is not None


@pytest.mark.asyncio
async def test_dedupe_links_duplicate():
    memory = FakeMemory()
    base = sample_to_ticket(SAMPLE_COMPLAINTS[0])
    base.embedding = [1.0, 0.0, 0.0]
    memory.tickets.append(base)

    dup = sample_to_ticket(SAMPLE_COMPLAINTS[0])
    dup.raw_text = base.raw_text  # identical → high mock embedding similarity
    dup.embedding = [0.99, 0.01, 0.0]

    llm = TokenRouterClient(TokenRouterSettings(tokenrouter_api_key=""))
    settings = OrchestratorSettings(triage_dedupe_enabled=True)
    base.status = "triaged"
    result = await triage_ticket(
        dup, memory, llm=llm, settings=settings, persist=False
    )
    assert result.dedupe_similar_to == base.id
    assert result.status == "failed"


def test_cosine_identical():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
