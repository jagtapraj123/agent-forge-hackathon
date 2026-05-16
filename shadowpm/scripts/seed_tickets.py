#!/usr/bin/env python3
"""Reset shadowpm/data/tickets.json to the two demo seed tickets."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SEED = _ROOT / "data" / "seed-tickets.json"
_TICKETS = _ROOT / "data" / "tickets.json"


def main() -> int:
    if not _SEED.is_file():
        print(f"Missing {_SEED}", file=sys.stderr)
        return 1

    # Enrich seed rows with repro plan for the triaged bug ticket
    sys.path.insert(0, str(_ROOT / "services" / "orchestrator"))
    sys.path.insert(0, str(_ROOT / "services" / "shared"))
    from agents.triage import _orderflow_repro_plan  # noqa: E402
    from config import OrchestratorSettings  # noqa: E402
    from schemas import Ticket  # noqa: E402

    data = json.loads(_SEED.read_text(encoding="utf-8"))
    sales = OrchestratorSettings().target_staging_url.rstrip("/") + "/sales"
    rows = data.get("tickets", [])
    out_rows = []
    for row in rows:
        if row.get("classification") == "bug" and row.get("status") == "triaged":
            t = Ticket.model_validate(row)
            t.repro_plan = _orderflow_repro_plan(t.raw_text, sales)
            row = t.model_dump(mode="json")
            row.pop("embedding", None)
        out_rows.append(row)

    payload = {"tickets": out_rows}
    _TICKETS.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(out_rows)} tickets to {_TICKETS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
