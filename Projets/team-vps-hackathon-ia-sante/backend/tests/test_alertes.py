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
from service.alertes import LitInconnuError, declencher_alerte, premier_lit_a_simuler
from service.demo import LITS_DEMO
from service.plan import charger_plan_defaut, ids_lits

CAPTEUR = "/api/capteurs/sortie-lit"
SIMULATION = "/api/admin/simulation/sortie-lit"

# Demo patients (main.seed_demo): p-001 to p-004 are monitored, p-005 and p-006 have the protocol "autonome".
LIT_SURVEILLE = LITS_DEMO["p-001"]
AUTRE_LIT_SURVEILLE = LITS_DEMO["p-002"]
LIT_AUTONOME = LITS_DEMO["p-005"]
LITS_AUTONOMES = {LITS_DEMO["p-005"], LITS_DEMO["p-006"]}
LIT_VIDE = next(bed for bed in ids_lits(charger_plan_defaut()) if bed not in LITS_DEMO.values())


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


def test_sensor_event_raises_an_alert(client, published):
    response = client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE})
    assert response.status_code == 201
    alert = response.json()
    assert (alert["code"], alert["seq"], alert["bedId"], alert["patientId"]) == ("ALERT-01", 1, LIT_SURVEILLE, "p-001")
    assert (alert["source"], alert["status"], alert["resolvedAt"]) == ("capteur", "active", None)
    assert published == [{"type": "alerte.creee", "bedId": LIT_SURVEILLE, "alertId": alert["id"]}]

    snapshot = client.get("/api/service").json()
    assert [(a["code"], a["bedId"]) for a in snapshot["alerts"]] == [("ALERT-01", LIT_SURVEILLE)]


def test_codes_follow_each_other(client):
    first = client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE}).json()
    second = client.post(CAPTEUR, json={"bedId": AUTRE_LIT_SURVEILLE}).json()
    assert (first["code"], second["code"]) == ("ALERT-01", "ALERT-02")


@pytest.mark.parametrize(
    ("bed_id", "reason"),
    [(LIT_VIDE, "lit-vide"), (LIT_AUTONOME, "sans-surveillance")],
)
def test_sensor_event_is_ignored(client, published, bed_id, reason):
    response = client.post(CAPTEUR, json={"bedId": bed_id})
    assert response.status_code == 200
    assert response.json() == {"ignoree": reason}
    assert published == []
    assert client.get("/api/service").json()["alerts"] == []


def test_bed_already_in_alert_is_ignored(client, published):
    assert client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE}).status_code == 201
    response = client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE})
    assert response.status_code == 200
    assert response.json() == {"ignoree": "alerte-deja-active"}
    assert len(published) == 1
    assert len(client.get("/api/service").json()["alerts"]) == 1


def test_unknown_bed_is_refused(client, published):
    for path in (CAPTEUR, SIMULATION):
        response = client.post(path, json={"bedId": "bed-999-z"})
        assert response.status_code == 404
        assert response.json()["detail"] == "Ce lit n’existe pas sur le plan."
    assert published == []


def test_sensor_event_without_bed_is_invalid(client):
    assert client.post(CAPTEUR, json={}).status_code == 422
    assert client.post(CAPTEUR, json={"bedId": ""}).status_code == 422


def test_sensor_key_is_required_when_configured(client, monkeypatch):
    monkeypatch.setenv("API_KEY", "cle-de-test")
    assert client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE}).status_code == 401
    assert client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE}, headers={"X-API-Key": "autre"}).status_code == 401
    accepted = client.post(CAPTEUR, json={"bedId": LIT_SURVEILLE}, headers={"X-API-Key": "cle-de-test"})
    assert accepted.status_code == 201


def test_simulator_uses_the_same_pipeline_without_key(client, published, monkeypatch):
    monkeypatch.setenv("API_KEY", "cle-de-test")
    response = client.post(SIMULATION, json={"bedId": AUTRE_LIT_SURVEILLE})
    assert response.status_code == 201
    alert = response.json()
    assert (alert["code"], alert["source"], alert["bedId"]) == ("ALERT-01", "simulation", AUTRE_LIT_SURVEILLE)
    assert published == [{"type": "alerte.creee", "bedId": AUTRE_LIT_SURVEILLE, "alertId": alert["id"]}]

    assert client.post(SIMULATION, json={"bedId": AUTRE_LIT_SURVEILLE}).json() == {"ignoree": "alerte-deja-active"}
    assert client.post(SIMULATION, json={"bedId": LIT_AUTONOME}).json() == {"ignoree": "sans-surveillance"}


def test_simulator_without_bed_picks_monitored_beds_in_plan_order(client):
    occupes = set(LITS_DEMO.values())
    surveilles = [bed for bed in ids_lits(charger_plan_defaut()) if bed in occupes and bed not in LITS_AUTONOMES]
    picked = []
    for _ in surveilles:
        response = client.post(SIMULATION)
        assert response.status_code == 201
        picked.append(response.json()["bedId"])
    assert picked == surveilles

    exhausted = client.post(SIMULATION, json={})
    assert exhausted.status_code == 409
    assert exhausted.json()["detail"] == "Aucun lit sous surveillance sans alerte active : rien à simuler."


def test_pipeline_rules_without_http(client, published):
    with SessionLocal() as session:
        assert premier_lit_a_simuler(session) == LIT_SURVEILLE

        raised = declencher_alerte(session, LIT_SURVEILLE, "capteur")
        assert raised.ignoree is None and raised.alerte is not None
        assert (raised.alerte.seq, raised.alerte.status, raised.alerte.source) == (1, "active", "capteur")

        assert declencher_alerte(session, LIT_SURVEILLE, "simulation").ignoree == "alerte-deja-active"
        assert declencher_alerte(session, LIT_VIDE, "capteur").ignoree == "lit-vide"
        assert declencher_alerte(session, LIT_AUTONOME, "capteur").ignoree == "sans-surveillance"
        with pytest.raises(LitInconnuError):
            declencher_alerte(session, "bed-999-z", "capteur")

        assert premier_lit_a_simuler(session) == AUTRE_LIT_SURVEILLE
    assert [event["type"] for event in published] == ["alerte.creee"]
