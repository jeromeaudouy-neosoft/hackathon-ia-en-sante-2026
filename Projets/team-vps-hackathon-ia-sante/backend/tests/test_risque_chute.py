import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./.test-veille.db"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from main import app

PATIENT_A_RISQUE = {
    "id_patient": "N001",
    "age": 87,
    "poids": 55,
    "antecedents": "Trouble neurocognitif; ostéoporose",
    "mode_de_vie": "EHPAD; dépendance importante",
    "traitements": "Lorazépam; furosémide",
    "presence_aidant": "Visites occasionnelles",
    "duree_hospitalisation": 8,
    "motif": "Infection urinaire",
    "mobilite": "Aide humaine",
    "situation": "Tentative de lever avec désorientation",
}
PATIENT_PEU_A_RISQUE = {
    "id_patient": "N002",
    "age": 35,
    "poids": 75,
    "antecedents": "Aucun antécédent notable",
    "mode_de_vie": "Domicile en couple; sportif",
    "traitements": "Paracétamol",
    "presence_aidant": "Visites quotidiennes",
    "duree_hospitalisation": 1,
    "motif": "Appendicectomie",
    "mobilite": "Autonome",
    "situation": "Repos calme",
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    with TestClient(app) as c:
        yield c


def test_predict_patient_a_risque(client):
    response = client.post("/api/risque-chute/predict", json=PATIENT_A_RISQUE)
    assert response.status_code == 200
    assert response.json() == {"id_patient": "N001", "risque": 0.84, "niveau": "élevé"}


def test_predict_batch_trie_par_risque(client):
    response = client.post("/api/risque-chute/predict/batch", json=[PATIENT_PEU_A_RISQUE, PATIENT_A_RISQUE])
    assert response.status_code == 200
    assert [p["id_patient"] for p in response.json()] == ["N001", "N002"]
    assert response.json()[1]["niveau"] == "faible"


def test_valeur_inconnue_refusee(client):
    response = client.post(
        "/api/risque-chute/predict", json={**PATIENT_A_RISQUE, "mode_de_vie": "Domicile seul; très actif"}
    )
    assert response.status_code == 422


# Profil au format du formulaire (listes fermées), équivalent de PATIENT_A_RISQUE
PROFIL_A_RISQUE = {
    "poids": 55,
    "antecedents": ["Trouble neurocognitif", "Ostéoporose"],
    "mode_de_vie": "EHPAD; dépendance importante",
    "traitements": ["Lorazépam", "Furosémide"],
    "presence_aidant": "Visites occasionnelles",
    "duree_hospitalisation": 8,
    "motif": "Infection urinaire",
    "mobilite": "Aide humaine",
    "situation": ["Tentative de lever sans aide", "Désorientation"],
}
PROFIL_NEUTRE = {
    "poids": 75,
    "antecedents": [],
    "mode_de_vie": "Domicile en couple; sportif",
    "traitements": [],
    "presence_aidant": "Visites quotidiennes",
    "motif": "Autre motif",
    "mobilite": "Autonome",
    "situation": [],
}


def test_creation_patient_avec_profil_calcule_le_risque(client, monkeypatch):
    # Appel interne au modèle : aucune clé n'est demandée, même si API_KEY est définie
    monkeypatch.setenv("API_KEY", "cle-de-test")
    response = client.post(
        "/api/patients",
        json={"name": "Patient IA", "room": "Chambre 42", "age": 87, "factors": [], "profil": PROFIL_A_RISQUE},
    )
    assert response.status_code == 201
    episode = response.json()["episodes"][0]
    assert episode["riskSource"] == "modele-ia"
    assert episode["risk"] >= 60
    assert episode["profil"]["traitements"] == ["Lorazépam", "Furosémide"]


def _toutes_colonnes():
    from risque_chute.router import charger_modele

    return charger_modele()["colonnes"]


@pytest.mark.parametrize(
    "champ, liste, prefixe",
    [
        ("antecedents", "ANTECEDENTS", "ATCD_"),
        ("traitements", "TRAITEMENTS", "Med_"),
        ("motif", "MOTIFS", "Motif_"),
        ("situation", "SIGNAUX", "Signal_"),
    ],
)
def test_chaque_choix_active_la_bonne_colonne_du_modele(champ, liste, prefixe):
    """Chaque choix proposé active exactement la colonne attendue du modèle (ou aucune si None)."""
    import pandas as pd

    from risque_chute import choix
    from risque_chute.encodage import encoder_patients
    from risque_chute.schemas import ProfilPatient

    for colonne, valeurs in getattr(choix, liste).items():
        for valeur in valeurs:
            profil = ProfilPatient(**{**PROFIL_NEUTRE, champ: valeur if champ == "motif" else [valeur]})
            enc = encoder_patients(pd.DataFrame([profil.vers_patient(age=80).vers_ligne_csv()]), _toutes_colonnes())
            actives = [c for c in enc.columns if c.startswith(prefixe) and enc[c].iloc[0] == 1]
            assert actives == ([colonne] if colonne else []), f"{valeur!r} active {actives}"


@pytest.mark.parametrize(
    "constante_front, liste",
    [
        ("ANTECEDENTS", "ANTECEDENTS"),
        ("TRAITEMENTS", "TRAITEMENTS"),
        ("MOTIFS", "MOTIFS"),
        ("SIGNAUX", "SIGNAUX"),
    ],
)
def test_listes_identiques_frontend_backend(constante_front, liste):
    """Le formulaire du frontend propose exactement les choix acceptés par le backend."""
    import re

    from risque_chute import choix

    page = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "choix.ts"
    if not page.exists():
        pytest.skip("frontend absent")
    texte = page.read_text(encoding="utf-8").replace("\r\n", "\n")
    bloc = re.search(rf"const {constante_front} = \[(.*?)\n\];", texte, re.S).group(1)
    groupes = re.findall(r"choix: \[(.*?)\]", bloc, re.S)
    choix_frontend = [c for groupe in groupes for c in re.findall(r'"([^"]+)"', groupe)]
    assert sorted(choix_frontend) == sorted(choix.tous(getattr(choix, liste)))


@pytest.mark.parametrize(
    "champ, valeur",
    [
        ("antecedents", ["Asthme"]),
        ("traitements", ["Aspirine"]),
        ("motif", "Fracture"),
        ("situation", ["Chute"]),
    ],
)
def test_valeur_hors_liste_refusee(client, champ, valeur):
    response = client.post(
        "/api/patients",
        json={"name": "X", "room": "Chambre 1", "age": 70, "profil": {**PROFIL_NEUTRE, champ: valeur}},
    )
    assert response.status_code == 422


def test_creation_patient_sans_profil_garde_le_risque_saisi(client):
    response = client.post(
        "/api/patients", json={"name": "Patient manuel", "room": "Chambre 43", "age": 80, "risk": 35}
    )
    assert response.status_code == 201
    assert response.json()["episodes"][0]["risk"] == 35
    assert "profil" not in response.json()["episodes"][0]


def test_cle_api_exigee_si_definie(client, monkeypatch):
    monkeypatch.setenv("API_KEY", "cle-de-test")
    assert client.post("/api/risque-chute/predict", json=PATIENT_A_RISQUE).status_code == 401
    ok = client.post("/api/risque-chute/predict", json=PATIENT_A_RISQUE, headers={"X-API-Key": "cle-de-test"})
    assert ok.status_code == 200
