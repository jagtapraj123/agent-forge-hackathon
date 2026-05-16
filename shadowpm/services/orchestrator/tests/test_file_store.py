"""File ticket store — screenshots on disk, paths in tickets.json."""

import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest

_ORCH = Path(__file__).resolve().parents[1]
_SHARED = _ORCH.parent / "shared"
sys.path.insert(0, str(_SHARED))
sys.path.insert(0, str(_ORCH))

import file_store  # noqa: E402
from file_store import FileTicketStore  # noqa: E402
from schemas import ReproArtifact, Ticket  # noqa: E402


def test_default_tickets_file_is_downloads():
    assert file_store.TICKETS_FILE == Path("/Users/rajjagtap/Downloads/tickets.json")


@pytest.fixture
def isolated_store(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setattr("file_store.DATA_DIR", data)
    monkeypatch.setattr("file_store.TICKETS_FILE", data / "tickets.json")
    monkeypatch.setattr("file_store.SCREENSHOTS_DIR", data / "screenshots")
    monkeypatch.setattr("file_store.SHADOWPM_ROOT", tmp_path)
    return FileTicketStore()


def test_screenshot_saved_as_file_not_inline(isolated_store):
    ticket_id = uuid4()
    ref = isolated_store.save_screenshot(ticket_id, 0, b"\x89PNG\r\n\x1a\n")
    assert ref == f"screenshots/{ticket_id}/step_0.png"
    assert not ref.startswith("data:")

    png_path = file_store.DATA_DIR / ref
    assert png_path.is_file()
    assert png_path.read_bytes() == b"\x89PNG\r\n\x1a\n"


def test_persist_roundtrip(isolated_store):
    ticket = Ticket(source="slack", raw_text="bug report here", author_id="u1")
    ticket.repro_artifact = ReproArtifact(
        success=True,
        screenshots=[isolated_store.save_screenshot(ticket.id, 0, b"png-bytes")],
    )
    isolated_store.create(ticket)

    raw = json.loads(file_store.TICKETS_FILE.read_text())
    assert "data:image" not in file_store.TICKETS_FILE.read_text()
    assert raw["tickets"][0]["repro_artifact"]["screenshots"] == [
        f"screenshots/{ticket.id}/step_0.png"
    ]

    reloaded = FileTicketStore()
    loaded = reloaded.get(ticket.id)
    assert loaded is not None
    assert loaded.repro_artifact.screenshots[0].startswith("screenshots/")


def test_migrates_legacy_data_urls(isolated_store, tmp_path, monkeypatch):
    ticket_id = uuid4()
    inline = "data:image/png;base64," + __import__("base64").b64encode(b"png").decode()
    payload = {
        "tickets": [
            {
                "id": str(ticket_id),
                "source": "slack",
                "raw_text": "legacy",
                "author_id": "u1",
                "status": "reproduced",
                "repro_artifact": {
                    "success": True,
                    "screenshots": [inline],
                    "console_errors": [],
                    "network_failures": [],
                },
            }
        ]
    }
    file_store.TICKETS_FILE.write_text(json.dumps(payload))

    store = FileTicketStore()
    loaded = store.get(ticket_id)
    assert loaded is not None
    ref = loaded.repro_artifact.screenshots[0]
    assert ref.startswith("screenshots/")
    assert (file_store.DATA_DIR / ref).is_file()
    assert "data:image" not in file_store.TICKETS_FILE.read_text()
