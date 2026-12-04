import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from db import Patient, SessionLocal
from main import app
from service import affectation
from service.demo import LITS_DEMO
from service.plan import charger_plan_defaut, ids_lits

LIT_OCCUPE = LITS_DEMO["p-001"]
LITS_LIBRES = [bed for bed in ids_lits(charger_plan_defaut()) if bed not in LITS_DEMO.values()]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("API_KEY", raising=False)
    with TestClient(app) as c:
        assert c.post("/api/demo/reset").status_code == 200
        yield c


def nouveau_patient(client: TestClient, name: str = "Patient Sans Lit") -> str:
    response = client.post("/api/patients", json={"name": name, "room": "À placer", "age": 80, "factors": []})
    assert response.status_code == 201
    return response.json()["id"]


def test_patient_without_bed_is_assigned_to_a_free_bed(client, monkeypatch):
    published: list[dict] = []
    monkeypatch.setattr(affectation, "publier", published.append)
    patient_id = nouveau_patient(client)
    bed_id = LITS_LIBRES[0]
    room = next(room for room in charger_plan_defaut()["rooms"] if any(bed["id"] == bed_id for bed in room["beds"]))

    response = client.post(f"/api/lits/{bed_id}/affectation", json={"patientId": patient_id})
    assert response.status_code == 201
    assert (response.json()["id"], response.json()["bedId"]) == (patient_id, bed_id)
    assert published == [{"type": "service.modifie"}]

    snapshot = client.get("/api/service").json()
    assert {p["id"]: p["bedId"] for p in snapshot["patients"]}[patient_id] == bed_id
    state = client.get("/api/state").json()
    assert next(p for p in state["patients"] if p["id"] == patient_id)["room"] == f"Chambre {room['number']}"


def test_assignment_is_refused_on_an_occupied_bed_or_for_a_patient_with_a_bed(client):
    patient_id = nouveau_patient(client)

    occupied = client.post(f"/api/lits/{LIT_OCCUPE}/affectation", json={"patientId": patient_id})
    assert (occupied.status_code, occupied.json()["detail"]) == (409, "Ce lit est déjà occupé.")

    already = client.post(f"/api/lits/{LITS_LIBRES[0]}/affectation", json={"patientId": "p-002"})
    assert (already.status_code, already.json()["detail"]) == (409, "Ce patient a déjà un lit.")


def test_assignment_needs_a_known_bed_and_an_active_patient(client):
    patient_id = nouveau_patient(client)

    unknown_bed = client.post("/api/lits/bed-999-z/affectation", json={"patientId": patient_id})
    assert (unknown_bed.status_code, unknown_bed.json()["detail"]) == (404, "Ce lit n’existe pas sur le plan.")

    unknown_patient = client.post(f"/api/lits/{LITS_LIBRES[0]}/affectation", json={"patientId": "inconnu"})
    assert (unknown_patient.status_code, unknown_patient.json()["detail"]) == (404, "Patient introuvable.")

    assert client.post(f"/api/lits/{LITS_LIBRES[0]}/affectation", json={}).status_code == 422


def test_bed_of_a_discharged_patient_can_be_assigned_again(client):
    with SessionLocal() as session:
        session.get(Patient, "p-001").status = "archived"
        session.commit()
    patient_id = nouveau_patient(client)

    response = client.post(f"/api/lits/{LIT_OCCUPE}/affectation", json={"patientId": patient_id})
    assert response.status_code == 201
    snapshot = client.get("/api/service").json()
    assert {p["bedId"]: p["id"] for p in snapshot["patients"]}[LIT_OCCUPE] == patient_id
