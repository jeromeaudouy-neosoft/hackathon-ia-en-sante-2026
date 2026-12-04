"""Router of the ward service, included by main.py. Shared, additive: each track includes
its module's router here."""

from fastapi import APIRouter

from . import affectation, alertes, capteurs, etat, evenements

router = APIRouter()
router.include_router(etat.router)
router.include_router(capteurs.router)
router.include_router(alertes.router)
router.include_router(affectation.router)
router.include_router(evenements.router)
