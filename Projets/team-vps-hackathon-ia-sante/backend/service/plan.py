"""Floor plan documents (D6). Track A adds PUT /api/etages/{id}/plan here (step A4)."""

import json
from pathlib import Path
from typing import Any

PLAN_DEFAUT_PATH = Path(__file__).with_name("plan_defaut.json")


def charger_plan_defaut() -> dict[str, Any]:
    """The default plan, identical to frontend/src/lib/plan/plan-defaut.json (test-checked)."""
    return json.loads(PLAN_DEFAUT_PATH.read_text(encoding="utf-8"))


def ids_lits(layout: dict[str, Any]) -> list[str]:
    """Bed section ids of a plan, room by room."""
    return [bed["id"] for room in layout.get("rooms", []) for bed in room.get("beds", [])]
