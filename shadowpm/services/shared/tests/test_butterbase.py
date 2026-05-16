"""Butterbase client + row mapping tests (mocked HTTP)."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
import pytest
import respx

from butterbase import (
    ButterbaseClient,
    ButterbaseSettings,
    row_to_ticket,
    ticket_to_row,
)
from schemas import ActionStep, ReproArtifact, ReproPlan, Ticket


@pytest.fixture
def settings() -> ButterbaseSettings:
    return ButterbaseSettings(
        butterbase_project_id="app_test123",
        butterbase_api_key="bb_sk_test",
        butterbase_endpoint="https://api.butterbase.ai",
    )


@pytest.fixture
def client(settings: ButterbaseSettings) -> ButterbaseClient:
    return ButterbaseClient(settings)


def test_ticket_row_roundtrip():
    ticket = Ticket(
        id=uuid4(),
        source="discord",
        raw_text="Button broken",
        author_id="user_1",
        classification="bug",
        repro_plan=ReproPlan(
            target_url="https://staging.example.com",
            steps=[ActionStep(action="click", selector="#login")],
            expected_failure="500 on submit",
        ),
        repro_artifact=ReproArtifact(
            success=True,
            screenshots=["obj_abc"],
            console_errors=["TypeError: x"],
        ),
        status="reproduced",
        created_at=datetime(2026, 5, 16, 12, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 16, 12, 5, tzinfo=timezone.utc),
    )
    row = ticket_to_row(ticket)
    restored = row_to_ticket(row)
    assert restored.id == ticket.id
    assert restored.repro_plan is not None
    assert restored.repro_plan.steps[0].selector == "#login"
    assert restored.repro_artifact is not None
    assert restored.repro_artifact.screenshots == ["obj_abc"]


@respx.mock
@pytest.mark.asyncio
async def test_insert_and_get_ticket(client: ButterbaseClient, settings: ButterbaseSettings):
    ticket_id = uuid4()
    row = {
        "id": str(ticket_id),
        "source": "slack",
        "raw_text": "crash on save",
        "author_id": "U123",
        "status": "new",
        "repro_attempts": 0,
        "created_at": "2026-05-16T12:00:00Z",
        "updated_at": "2026-05-16T12:00:00Z",
    }
    respx.post(f"https://api.butterbase.ai/v1/{settings.app_id}/tickets").mock(
        return_value=httpx.Response(201, json=row)
    )
    respx.get(
        f"https://api.butterbase.ai/v1/{settings.app_id}/tickets/{ticket_id}"
    ).mock(return_value=httpx.Response(200, json=row))

    ticket = Ticket(source="slack", raw_text="crash on save", author_id="U123", id=ticket_id)
    inserted = await client.insert_ticket(ticket)
    assert inserted.status == "new"

    fetched = await client.get_ticket(ticket_id)
    assert fetched is not None
    assert fetched.raw_text == "crash on save"


@respx.mock
@pytest.mark.asyncio
async def test_upload_bytes(client: ButterbaseClient, settings: ButterbaseSettings):
    respx.post(f"https://api.butterbase.ai/storage/{settings.app_id}/upload").mock(
        return_value=httpx.Response(
            200,
            json={
                "uploadUrl": "https://storage.example.com/put",
                "objectId": "obj_xyz",
                "expiresIn": 300,
            },
        )
    )
    respx.put("https://storage.example.com/put").mock(
        return_value=httpx.Response(200)
    )

    object_id = await client.upload_bytes(
        filename="repro/t1/step_0.png",
        content=b"\x89PNG",
        content_type="image/png",
    )
    assert object_id == "obj_xyz"
