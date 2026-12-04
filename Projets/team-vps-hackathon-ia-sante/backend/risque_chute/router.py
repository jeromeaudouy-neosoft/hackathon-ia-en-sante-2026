"""Routes du modèle de risque de chute (entraîné dans train_model/exploration.ipynb).

Branché dans main.py via app.include_router(). Le modèle est chargé au premier appel,
il n'a donc aucun impact sur le démarrage du reste de l'API.
"""

import os
import secrets
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import APIKeyHeader

from risque_chute.encodage import encoder_patients, niveau
from risque_chute.schemas import Patient, Prediction

# Par défaut : le modèle produit par train_model/exploration.ipynb
MODEL_PATH = Path(
    os.getenv(
        "MODEL_PATH",
        Path(__file__).resolve().parents[2] / "train_model" / "modele_chutes.joblib",
    )
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle(cle: str | None = Security(api_key_header)):
    """Clé exigée seulement si API_KEY est définie (le reste de l'API est sans authentification)."""
    attendue = os.getenv("API_KEY", "")
    if attendue and not (cle and secrets.compare_digest(cle, attendue)):
        raise HTTPException(status_code=401, detail="Clé API manquante ou invalide")


@lru_cache
def charger_modele() -> dict:
    return joblib.load(MODEL_PATH)


router = APIRouter(
    prefix="/api/risque-chute",
    tags=["Risque de chute (modèle IA)"],
    dependencies=[Depends(verifier_cle)],
)


def predire(patients: list[Patient]) -> list[Prediction]:
    charge = charger_modele()
    df = pd.DataFrame([p.vers_ligne_csv() for p in patients])
    try:
        X = encoder_patients(df, charge["colonnes"])
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    risques = charge["modele"].predict_proba(X)[:, 1]
    return [
        Prediction(id_patient=p.id_patient, risque=round(float(r), 2), niveau=niveau(r))
        for p, r in zip(patients, risques, strict=True)
    ]


def estimer_risque_pourcent(patient: Patient) -> int:
    """Risque en pourcentage (0-100), pour l'appel direct depuis le backend (sans clé API)."""
    return round(predire([patient])[0].risque * 100)


@router.post("/predict", response_model=Prediction)
def predict(patient: Patient):
    """Risque de chute d'un patient (modèle de démonstration, sans validation clinique)."""
    return predire([patient])[0]


@router.post("/predict/batch", response_model=list[Prediction])
def predict_batch(patients: list[Patient]):
    """Risque de chute de plusieurs patients, du plus au moins à risque."""
    if not patients:
        return []
    return sorted(predire(patients), key=lambda p: p.risque, reverse=True)
