import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from main import app


def test_demo_state_and_patient_lifecycle():
    with TestClient(app) as client:
        reset = client.post("/api/demo/reset")
        assert reset.status_code == 200
        initial = client.get("/api/state")
        assert initial.status_code == 200
        assert len([patient for patient in initial.json()["patients"] if patient["status"] == "active"]) == 7

        created = client.post(
            "/api/patients",
            json={"name": "Patiente de test", "room": "Chambre 99", "age": 84, "risk": 35, "factors": ["Instabilité"]},
        )
        assert created.status_code == 201
        patient = created.json()
        assert patient["episodes"][0]["assessments"] == []

        assessment = {
            "id": "assessment-test",
            "type": "entree",
            "date": "2026-12-03",
            "patientReport": {"hasFallen": "oui", "fear": "non"},
            "tests": {
                "tug": {"status": "realise", "seconds": 16},
                "gait": {"status": "realise", "speed": 0.75, "time4m": 6},
                "additional": {},
            },
            "notes": "",
        }
        saved = client.post(f"/api/patients/{patient['id']}/assessments", json={"assessment": assessment})
        assert saved.status_code == 200
        assert saved.json()["episodes"][0]["assessments"][0]["tests"]["tug"]["seconds"] == 16

        plan = client.put(f"/api/patients/{patient['id']}/actions", json={"actions": ["chaussage"]})
        assert plan.status_code == 200
        assert plan.json()["episodes"][0]["actions"] == ["chaussage"]

        exit_assessment = {**assessment, "id": "assessment-exit", "type": "sortie"}
        discharged = client.post(f"/api/patients/{patient['id']}/assessments", json={"assessment": exit_assessment})
        assert discharged.status_code == 200
        assert discharged.json()["status"] == "archived"

        restored = client.post(f"/api/patients/{patient['id']}/restore")
        assert restored.status_code == 200
        assert restored.json()["status"] == "active"
        assert len(restored.json()["episodes"]) == 2
        assert restored.json()["episodes"][1]["assessments"] == []


def test_assessment_rejects_archived_patients():
    with TestClient(app) as client:
        client.post("/api/demo/reset")
        archived = next(
            patient for patient in client.get("/api/state").json()["patients"] if patient["status"] == "archived"
        )
        response = client.post(
            f"/api/patients/{archived['id']}/assessments",
            json={"assessment": {"id": "invalid", "type": "bilan", "date": "2026-12-03"}},
        )
        assert response.status_code == 409


def test_patient_profile_persists_and_validates_photo():
    with TestClient(app) as client:
        client.post("/api/demo/reset")
        patient = client.get("/api/state").json()["patients"][0]
        profile_url = f"/api/patients/{patient['id']}/profile"

        initial = client.get(profile_url)
        assert initial.status_code == 200
        assert initial.json()["sex"] == "non-renseigne"
        assert initial.json()["photoData"] is None

        profile = {
            "sex": "femme",
            "pathology": "Exemple de pathologie",
            "comments": "Commentaire de démonstration",
            "emergencyContactName": "Contact de test",
            "emergencyContactRelation": "Proche",
            "emergencyContactPhone": "0102030405",
            "photoData": (
                "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+"
                "aDsAAAAAASUVORK5CYII="
            ),
        }
        saved = client.put(profile_url, json=profile)
        assert saved.status_code == 200
        assert saved.json() == profile
        assert client.get(profile_url).json() == profile

        profile["photoData"] = "data:image/svg+xml;base64,PHN2Zz4="
        invalid_photo = client.put(profile_url, json=profile)
        assert invalid_photo.status_code == 422

        client.post("/api/demo/reset")
        reset_profile = client.get(profile_url)
        assert reset_profile.status_code == 200
        assert reset_profile.json()["comments"] == ""
        assert reset_profile.json()["photoData"] is None
