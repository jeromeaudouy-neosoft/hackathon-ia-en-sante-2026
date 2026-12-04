"""Bed-exit alerts: the single entry point of the sensor and of the simulator (D9), their
acknowledgement and their history (US 5.3, 4.2)."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db import Patient, get_session

from .etat import alerte_out, patient_service
from .evenements import publier
from .modeles import Alert, BedAssignment, Floor
from .plan import ids_lits
from .schemas import AlerteOut

router = APIRouter()

SourceAlerte = Literal["capteur", "simulation"]
MotifIgnore = Literal["lit-vide", "sans-surveillance", "alerte-deja-active"]
Resolution = Literal["acquittee", "sortie"]

# Two events arriving together may pick the same seq: the loser of the unique constraint retries.
ESSAIS_SEQ = 3


class LitInconnuError(LookupError):
    """The bed is on no floor plan."""


class AlerteInconnueError(LookupError):
    """No alert has this id."""


class AlerteDejaResolueError(Exception):
    """The alert is no longer active."""


@dataclass(frozen=True)
class Declenchement:
    """Outcome of a bed-exit event: the new alert, or why the event was ignored."""

    alerte: Alert | None
    ignoree: MotifIgnore | None


def lits_du_plan(session: Session) -> list[str]:
    """Every bed id of every floor, in plan order."""
    return [bed_id for floor in session.scalars(select(Floor).order_by(Floor.id)) for bed_id in ids_lits(floor.layout)]


def occupant_surveille(session: Session, bed_id: str) -> tuple[Patient | None, bool]:
    """The active occupant of a bed and whether a bed exit must raise an alert (D16)."""
    assignment = session.get(BedAssignment, bed_id)
    patient = session.get(Patient, assignment.patient_id) if assignment else None
    if patient is None or patient.status != "active":
        return None, False
    return patient, patient_service(patient, bed_id).protocole_mobilite != "autonome"


def alerte_active(session: Session, bed_id: str) -> Alert | None:
    return session.scalar(select(Alert).where(Alert.bed_id == bed_id, Alert.status == "active").limit(1))


def declencher_alerte(session: Session, bed_id: str, source: SourceAlerte) -> Declenchement:
    """Apply the bed-exit rules of D9 to one event. Raises LitInconnuError for a bed off the plan."""
    if bed_id not in lits_du_plan(session):
        raise LitInconnuError(bed_id)
    patient, surveille = occupant_surveille(session, bed_id)
    if patient is None:
        return Declenchement(None, "lit-vide")
    if not surveille:
        return Declenchement(None, "sans-surveillance")
    if alerte_active(session, bed_id) is not None:
        return Declenchement(None, "alerte-deja-active")

    for essai in range(ESSAIS_SEQ):
        alert = Alert(
            seq=(session.scalar(select(func.max(Alert.seq))) or 0) + 1,
            bed_id=bed_id,
            patient_id=patient.id,
            source=source,
            status="active",
            created_at=datetime.now(UTC),
        )
        session.add(alert)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            if essai == ESSAIS_SEQ - 1:
                raise
            continue
        publier({"type": "alerte.creee", "bedId": bed_id, "alertId": alert.id})
        return Declenchement(alert, None)
    raise AssertionError("unreachable")  # the loop returns or raises


def premier_lit_a_simuler(session: Session) -> str | None:
    """First monitored occupied bed without an active alert, in plan order (D9, simulator)."""
    for bed_id in lits_du_plan(session):
        _, surveille = occupant_surveille(session, bed_id)
        if surveille and alerte_active(session, bed_id) is None:
            return bed_id
    return None


def resoudre_alerte(session: Session, alert_id: int, resolution: Resolution = "acquittee") -> Alert:
    """Close one active alert and tell the browsers (alerte.resolue)."""
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise AlerteInconnueError(alert_id)
    if alert.status != "active":
        raise AlerteDejaResolueError(alert_id)
    alert.status = "resolue"
    alert.resolved_at = datetime.now(UTC)
    alert.resolution = resolution
    session.commit()
    publier({"type": "alerte.resolue", "bedId": alert.bed_id, "alertId": alert.id})
    return alert


def resoudre_alertes_patient(session: Session, patient_id: str, resolution: Resolution) -> list[Alert]:
    """Close every active alert of a patient, for the discharge route (step B4).

    Neither commits nor publishes: the caller's transaction and its own event
    (service.modifie) cover the change."""
    alerts = list(session.scalars(select(Alert).where(Alert.patient_id == patient_id, Alert.status == "active")))
    maintenant = datetime.now(UTC)
    for alert in alerts:
        alert.status = "resolue"
        alert.resolved_at = maintenant
        alert.resolution = resolution
    return alerts


def alertes_du_patient(session: Session, patient_id: str) -> list[Alert]:
    """Active and past alerts of a patient, newest first."""
    return list(session.scalars(select(Alert).where(Alert.patient_id == patient_id).order_by(Alert.seq.desc())))


@router.post("/api/alertes/{alert_id}/resolution", response_model=AlerteOut)
def acquitter_alerte(alert_id: int, session: Session = Depends(get_session)) -> AlerteOut:
    try:
        alert = resoudre_alerte(session, alert_id)
    except AlerteInconnueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cette alerte n’existe pas.") from None
    except AlerteDejaResolueError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette alerte est déjà résolue.") from None
    return alerte_out(alert)


@router.get("/api/patients/{patient_id}/alertes", response_model=list[AlerteOut])
def lister_alertes_patient(patient_id: str, session: Session = Depends(get_session)) -> list[AlerteOut]:
    if session.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient introuvable.")
    return [alerte_out(alert) for alert in alertes_du_patient(session, patient_id)]
