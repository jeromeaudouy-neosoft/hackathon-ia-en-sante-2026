import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from db import SessionLocal
from main import app
from service import alertes
from service.alertes import alertes_du_patient, declencher_alerte, resoudre_alertes_patient
from service.demo import LITS_DEMO

CAPTEUR = "/api/capteurs/sortie-lit"
LIT = LITS_DEMO["p-001"]
AUTRE_LIT = LITS_DEMO["p-002"]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("API_KEY", raising=False)
    with TestClient(app) as c:
        assert c.post("/api/demo/reset").status_code == 200
        yield c


@pytest.fixture
def published(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    events: list[dict] = []
    monkeypatch.setattr(alertes, "publier", events.append)
    return events


def test_acknowledging_an_alert_resolves_it(client, published):
    alert = client.post(CAPTEUR, json={"bedId": LIT}).json()

    response = client.post(f"/api/alertes/{alert['id']}/resolution")
    assert response.status_code == 200
    resolved = response.json()
    assert (resolved["id"], resolved["status"], resolved["resolution"]) == (alert["id"], "resolue", "acquittee")
    assert resolved["resolvedAt"] is not None
    assert published[-1] == {"type": "alerte.resolue", "bedId": LIT, "alertId": alert["id"]}
    assert client.get("/api/service").json()["alerts"] == []

    # The bed can raise a new alert, with the next code.
    again = client.post(CAPTEUR, json={"bedId": LIT})
    assert (again.status_code, again.json()["code"]) == (201, "ALERT-02")


def test_acknowledging_twice_or_an_unknown_alert_is_refused(client, published):
    alert = client.post(CAPTEUR, json={"bedId": LIT}).json()
    assert client.post(f"/api/alertes/{alert['id']}/resolution").status_code == 200

    twice = client.post(f"/api/alertes/{alert['id']}/resolution")
    assert twice.status_code == 409
    assert twice.json()["detail"] == "Cette alerte est déjà résolue."

    unknown = client.post("/api/alertes/9999/resolution")
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == "Cette alerte n’existe pas."
    assert [event["type"] for event in published] == ["alerte.creee", "alerte.resolue"]


def test_patient_alerts_are_listed_newest_first(client):
    first = client.post(CAPTEUR, json={"bedId": LIT}).json()
    client.post(f"/api/alertes/{first['id']}/resolution")
    client.post(CAPTEUR, json={"bedId": AUTRE_LIT})
    client.post(CAPTEUR, json={"bedId": LIT})

    response = client.get("/api/patients/p-001/alertes")
    assert response.status_code == 200
    assert [(a["code"], a["status"]) for a in response.json()] == [("ALERT-03", "active"), ("ALERT-01", "resolue")]

    assert client.get("/api/patients/p-003/alertes").json() == []
    unknown = client.get("/api/patients/inconnu/alertes")
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == "Patient introuvable."


def test_resolving_the_alerts_of_a_patient_at_discharge(client, published):
    with SessionLocal() as session:
        declencher_alerte(session, LIT, "capteur")
        declencher_alerte(session, AUTRE_LIT, "simulation")
        published.clear()

        closed = resoudre_alertes_patient(session, "p-001", "sortie")
        session.commit()
        assert [(a.bed_id, a.status, a.resolution) for a in closed] == [(LIT, "resolue", "sortie")]
        assert closed[0].resolved_at is not None
        assert published == []  # the discharge route publishes its own event

        assert [(a.status, a.resolution) for a in alertes_du_patient(session, "p-001")] == [("resolue", "sortie")]
        assert [(a.status, a.resolution) for a in alertes_du_patient(session, "p-002")] == [("active", None)]
        assert resoudre_alertes_patient(session, "p-001", "sortie") == []
