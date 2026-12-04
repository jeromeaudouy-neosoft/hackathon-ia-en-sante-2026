"""Assigning an active patient who has no bed to a free bed of the plan.

Local demonstration, outside the tracks of the floor-plan-dashboard proposal: its step B3
(POST /api/lits/{bed_id}/admission) creates the patient with the admission form; this route
only places a patient who already exists, such as one created from /suivi.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import Patient, get_session

from .etat import patient_service
from .evenements import publier
from .modeles import BedAssignment, Floor
from .schemas import CamelModel, PatientServiceOut

router = APIRouter()


class AffectationIn(CamelModel):
    patient_id: str = Field(min_length=1, max_length=36)


def numero_chambre(session: Session, bed_id: str) -> str | None:
    """Number of the room holding a bed, None when the bed is on no plan."""
    for floor in session.scalars(select(Floor).order_by(Floor.id)):
        for room in floor.layout.get("rooms", []):
            if any(bed["id"] == bed_id for bed in room.get("beds", [])):
                return str(room["number"])
    return None


def affecter_patient(session: Session, bed_id: str, patient_id: str) -> Patient:
    """Place the patient in the bed and tell the browsers. Raises HTTPException on a refusal."""
    numero = numero_chambre(session, bed_id)
    if numero is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ce lit n’existe pas sur le plan.")
    patient = session.get(Patient, patient_id)
    if patient is None or patient.status != "active":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient introuvable.")
    occupation = session.get(BedAssignment, bed_id)
    if occupation is not None:
        occupant = session.get(Patient, occupation.patient_id)
        if occupant is not None and occupant.status == "active":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce lit est déjà occupé.")
        # Bed left by a patient discharged from /suivi: the plan shows it free, so it is.
        session.delete(occupation)
        session.flush()
    if session.scalar(select(BedAssignment).where(BedAssignment.patient_id == patient_id)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce patient a déjà un lit.")
    session.add(BedAssignment(bed_id=bed_id, patient_id=patient_id))
    patient.room = f"Chambre {numero}"  # the list interface shows this text
    session.commit()
    publier({"type": "service.modifie"})
    return patient


@router.post("/api/lits/{bed_id}/affectation", response_model=PatientServiceOut, status_code=status.HTTP_201_CREATED)
def affecter(bed_id: str, body: AffectationIn, session: Session = Depends(get_session)) -> PatientServiceOut:
    return patient_service(affecter_patient(session, bed_id, body.patient_id), bed_id)
