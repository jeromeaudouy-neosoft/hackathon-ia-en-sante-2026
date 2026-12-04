"""Bed-exit events: the under-bed sensor's endpoint (US 5.1) and the demo simulator (US 5.4).

Both go through alertes.declencher_alerte (D9). The sensor endpoint takes the optional
X-API-Key of risque_chute; the simulator has no key, the browser cannot hold a secret.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from db import get_session
from risque_chute.router import verifier_cle

from .alertes import LitInconnuError, SourceAlerte, declencher_alerte, premier_lit_a_simuler
from .etat import alerte_out
from .schemas import AlerteIgnoreeOut, AlerteOut, SimulationSortieLitIn, SortieLitIn

router = APIRouter()

REPONSES = {
    status.HTTP_200_OK: {"model": AlerteIgnoreeOut, "description": "Événement ignoré (lit vide, sans surveillance…)"},
    status.HTTP_404_NOT_FOUND: {"description": "Lit absent du plan"},
}


def signaler_sortie_lit(session: Session, bed_id: str, source: SourceAlerte) -> AlerteOut | JSONResponse:
    """201 with the new alert, or 200 with the reason the event was ignored."""
    try:
        resultat = declencher_alerte(session, bed_id, source)
    except LitInconnuError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ce lit n’existe pas sur le plan.") from None
    if resultat.alerte is None:
        ignoree = AlerteIgnoreeOut(ignoree=resultat.ignoree or "lit-vide")
        return JSONResponse(status_code=status.HTTP_200_OK, content=ignoree.model_dump(by_alias=True))
    return alerte_out(resultat.alerte)


@router.post(
    "/api/capteurs/sortie-lit",
    response_model=AlerteOut,
    status_code=status.HTTP_201_CREATED,
    responses=REPONSES,
    dependencies=[Depends(verifier_cle)],
)
def sortie_lit_capteur(body: SortieLitIn, session: Session = Depends(get_session)) -> AlerteOut | JSONResponse:
    return signaler_sortie_lit(session, body.bed_id, "capteur")


@router.post(
    "/api/admin/simulation/sortie-lit",
    response_model=AlerteOut,
    status_code=status.HTTP_201_CREATED,
    responses={**REPONSES, status.HTTP_409_CONFLICT: {"description": "Aucun lit à simuler"}},
)
def simuler_sortie_lit(
    body: SimulationSortieLitIn | None = None, session: Session = Depends(get_session)
) -> AlerteOut | JSONResponse:
    bed_id = body.bed_id if body else None
    if bed_id is None:
        bed_id = premier_lit_a_simuler(session)
        if bed_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Aucun lit sous surveillance sans alerte active : rien à simuler.",
            )
    return signaler_sortie_lit(session, bed_id, "simulation")
