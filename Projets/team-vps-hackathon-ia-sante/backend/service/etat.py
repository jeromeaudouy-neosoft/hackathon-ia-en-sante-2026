"""GET /api/service: the ward snapshot the browser re-reads after every event (D3)."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import Patient, get_session

from .modeles import Alert, BedAssignment, Floor, code_alerte
from .protocole import niveau_risque, protocole_par_defaut
from .schemas import AlerteOut, EtageOut, FloorPlan, PatientServiceOut, ServiceOut

router = APIRouter()


def patient_service(patient: Patient, bed_id: str | None) -> PatientServiceOut:
    """Snapshot view of an active patient, from its current episode."""
    episode: dict[str, Any] = patient.episodes[-1] if patient.episodes else {}
    risk = episode.get("risk")
    level = episode.get("riskLevel") or (niveau_risque(risk) if risk is not None else None)
    protocol = episode.get("protocoleMobilite") or protocole_par_defaut(level or "faible")
    return PatientServiceOut(
        id=patient.id,
        name=patient.name,
        age=patient.age,
        bed_id=bed_id,
        active_since=patient.active_since,
        risk=risk,
        risk_level=level,
        protocole_mobilite=protocol,
        admission=episode.get("admission"),
        notes=episode.get("notes", []),
    )


def alerte_out(alert: Alert) -> AlerteOut:
    return AlerteOut(
        id=alert.id,
        seq=alert.seq,
        code=code_alerte(alert.seq),
        bed_id=alert.bed_id,
        patient_id=alert.patient_id,
        source=alert.source,
        status=alert.status,
        created_at=alert.created_at,
        resolved_at=alert.resolved_at,
        resolution=alert.resolution,
    )


def etat_service(session: Session) -> ServiceOut:
    floor = session.scalar(select(Floor).order_by(Floor.id).limit(1))
    if floor is None:
        raise HTTPException(status_code=503, detail="Le plan d’étage n’est pas initialisé.")
    beds = {a.patient_id: a.bed_id for a in session.scalars(select(BedAssignment))}
    patients = session.scalars(select(Patient).where(Patient.status == "active").order_by(Patient.name))
    alerts = session.scalars(select(Alert).where(Alert.status == "active").order_by(Alert.seq))
    return ServiceOut(
        floor=EtageOut(
            id=floor.id,
            name=floor.name,
            sector=floor.sector,
            care_setting=floor.care_setting,
            version=floor.version,
            layout=FloorPlan.model_validate(floor.layout),
        ),
        patients=[patient_service(patient, beds.get(patient.id)) for patient in patients],
        alerts=[alerte_out(alert) for alert in alerts],
    )


@router.get("/api/service", response_model=ServiceOut)
def get_service(session: Session = Depends(get_session)) -> ServiceOut:
    return etat_service(session)
