import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from db import SessionLocal
from main import app
from service.demo import LITS_DEMO
from service.evenements import publier
from service.modeles import Alert, Floor, code_alerte
from service.plan import PLAN_DEFAUT_PATH, charger_plan_defaut, ids_lits
from service.protocole import niveau_risque, protocole_par_defaut


@pytest.fixture
def client():
    with TestClient(app) as c:
        assert c.post("/api/demo/reset").status_code == 200
        yield c


def ajouter_alerte(seq: int, bed_id: str, patient_id: str, status: str = "active") -> None:
    with SessionLocal() as session:
        session.add(
            Alert(
                seq=seq,
                bed_id=bed_id,
                patient_id=patient_id,
                source="simulation",
                status=status,
                created_at=datetime(2026, 12, 4, 10, 0, tzinfo=UTC),
            )
        )
        session.commit()


def test_snapshot_after_reset(client):
    response = client.get("/api/service")
    assert response.status_code == 200
    body = response.json()

    floor = body["floor"]
    assert (floor["name"], floor["sector"], floor["careSetting"], floor["version"]) == (
        "Étage 2",
        "Ortho & gériatrie",
        "hospitalisation",
        1,
    )
    assert floor["layout"]["gridSize"] == 20
    assert len(ids_lits(floor["layout"])) == 12

    patients = {patient["id"]: patient for patient in body["patients"]}
    assert len(patients) == 7
    # p-008 is the demo patient without a bed, placed from the plan.
    assert {patient_id: patient["bedId"] for patient_id, patient in patients.items()} == {**LITS_DEMO, "p-008": None}
    assert (patients["p-001"]["risk"], patients["p-001"]["riskLevel"]) == (78, "élevé")
    assert patients["p-003"]["riskLevel"] == "modéré"
    assert patients["p-005"]["riskLevel"] == "faible"
    assert patients["p-001"]["protocoleMobilite"] == "surveillance"
    assert patients["p-005"]["protocoleMobilite"] == "autonome"
    assert patients["p-001"]["admission"] is None
    assert patients["p-001"]["notes"] == []
    assert body["alerts"] == []


def test_snapshot_lists_active_alerts_only(client):
    ajouter_alerte(7, "bed-204-a", "p-004")
    ajouter_alerte(3, "bed-201-a", "p-001", status="resolue")

    alerts = client.get("/api/service").json()["alerts"]
    assert [(a["code"], a["bedId"], a["patientId"], a["status"]) for a in alerts] == [
        ("ALERT-07", "bed-204-a", "p-004", "active")
    ]

    client.post("/api/demo/reset")
    assert client.get("/api/service").json()["alerts"] == []


def test_patient_without_bed_has_derived_level(client):
    created = client.post(
        "/api/patients", json={"name": "Patient sans lit", "room": "Chambre 99", "age": 80, "risk": 45}
    )
    assert created.status_code == 201

    patients = {patient["id"]: patient for patient in client.get("/api/service").json()["patients"]}
    patient = patients[created.json()["id"]]
    assert (patient["bedId"], patient["riskLevel"], patient["protocoleMobilite"]) == (None, "modéré", "surveillance")


def test_snapshot_without_floor_is_503(client):
    with SessionLocal() as session:
        session.execute(delete(Floor))
        session.commit()
    response = client.get("/api/service")
    assert response.status_code == 503
    assert "plan" in response.json()["detail"]


def test_default_plan_identical_frontend_backend():
    """The seeded plan and frontend/src/lib/plan/plan-defaut.json are the same document."""
    frontend = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "plan" / "plan-defaut.json"
    if not frontend.exists():
        pytest.skip("frontend absent")
    assert json.loads(frontend.read_text(encoding="utf-8")) == charger_plan_defaut()
    assert PLAN_DEFAUT_PATH.exists()


@pytest.mark.parametrize(
    ("risque", "niveau", "protocole"),
    [
        (0, "faible", "autonome"),
        (29, "faible", "autonome"),
        (30, "modéré", "surveillance"),
        (60, "élevé", "surveillance"),
    ],
)
def test_niveau_et_protocole_par_defaut(risque, niveau, protocole):
    assert niveau_risque(risque) == niveau
    assert protocole_par_defaut(niveau) == protocole


def test_code_alerte_and_publier_stub():
    assert code_alerte(7) == "ALERT-07"
    assert code_alerte(123) == "ALERT-123"
    assert publier({"type": "service.modifie"}) is None
