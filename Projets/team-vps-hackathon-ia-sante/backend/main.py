from __future__ import annotations

import asyncio
import base64
import binascii
import os
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import date
from typing import Any, Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import Base, Facility, Patient, PatientProfile, SessionLocal, engine, get_session
from risque_chute.router import estimer_risque_pourcent
from risque_chute.router import router as risque_chute_router
from risque_chute.schemas import ProfilPatient
from service.demo import seed_service, vider_service
from service.evenements import diffuseur, publier
from service.protocole import niveau_risque, protocole_par_defaut
from service.router import router as service_router


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    room: str
    age: int
    status: str
    active_since: date = Field(serialization_alias="activeSince")
    status_events: list[dict[str, Any]] = Field(serialization_alias="statusEvents")
    episodes: list[dict[str, Any]]
    factors: list[str]


class PatientProfileOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sex: str
    pathology: str
    comments: str
    emergency_contact_name: str = Field(serialization_alias="emergencyContactName")
    emergency_contact_relation: str = Field(serialization_alias="emergencyContactRelation")
    emergency_contact_phone: str = Field(serialization_alias="emergencyContactPhone")
    photo_data: str | None = Field(serialization_alias="photoData")


class StateOut(BaseModel):
    facility: str
    patients: list[PatientOut]


class FacilityUpdate(BaseModel):
    facility: str = Field(min_length=1, max_length=120)


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    room: str = Field(min_length=1, max_length=80)
    age: int = Field(ge=18, le=120)
    risk: int = Field(ge=0, le=100, default=35)
    factors: list[str] = Field(default_factory=list)
    # Si fourni, le risque est calculé par le modèle IA et remplace "risk"
    profil: ProfilPatient | None = None


class PatientProfileUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    sex: Literal["femme", "homme", "autre", "non-renseigne"]
    pathology: str = Field(max_length=1000)
    comments: str = Field(max_length=3000)
    emergency_contact_name: str = Field(validation_alias="emergencyContactName", max_length=120)
    emergency_contact_relation: str = Field(validation_alias="emergencyContactRelation", max_length=80)
    emergency_contact_phone: str = Field(validation_alias="emergencyContactPhone", max_length=40)
    photo_data: str | None = Field(validation_alias="photoData", max_length=7_000_100)

    @field_validator("photo_data")
    @classmethod
    def validate_photo_data(cls, value: str | None) -> str | None:
        if value is None:
            return None

        header, separator, encoded = value.partition(",")
        allowed_types = {
            "data:image/jpeg;base64": "jpeg",
            "data:image/png;base64": "png",
            "data:image/webp;base64": "webp",
        }
        image_type = allowed_types.get(header)
        if not separator or image_type is None:
            raise ValueError("La photo doit être au format JPEG, PNG ou WebP.")
        try:
            image = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError("La photo est invalide.") from error
        if len(image) > 5 * 1024 * 1024:
            raise ValueError("La photo ne doit pas dépasser 5 Mo.")
        valid_signature = (
            image.startswith(b"\xff\xd8\xff")
            if image_type == "jpeg"
            else image.startswith(b"\x89PNG\r\n\x1a\n")
            if image_type == "png"
            else image.startswith(b"RIFF") and image[8:12] == b"WEBP"
        )
        if not valid_signature:
            raise ValueError("Le contenu de la photo ne correspond pas à son format.")
        return value


class AssessmentCreate(BaseModel):
    assessment: dict[str, Any]


class ActionsUpdate(BaseModel):
    actions: list[str]


def current_episode(patient: Patient) -> dict[str, Any]:
    if not patient.episodes:
        raise HTTPException(status_code=409, detail="Aucun séjour actif n’est associé à ce patient.")
    return patient.episodes[-1]


def seed_demo(session: Session) -> None:
    if session.get(Facility, 1) is None:
        session.add(Facility(id=1, name="Les Jardins de la Paix"))
    if session.scalar(select(Patient.id).limit(1)) is not None:
        seed_service(session, assign_demo_patients=False)
        session.commit()
        return

    examples = [
        (
            "p-001",
            "Jeanne Moreau",
            "Chambre 201",
            87,
            78,
            ["Équilibre fragile", "Aide à la marche", "Chute récente"],
            date(2026, 10, 12),
            "active",
            None,
            ["accompagnement", "environnement"],
        ),
        (
            "p-002",
            "Marcel Bernard",
            "Chambre 202",
            91,
            64,
            ["Troubles de l’équilibre", "Levers nocturnes"],
            date(2026, 11, 3),
            "active",
            None,
            ["environnement", "transmissions"],
        ),
        (
            "p-003",
            "Louise Petit",
            "Chambre 203",
            83,
            52,
            ["Fatigue", "Traitement à surveiller"],
            date(2026, 9, 18),
            "active",
            None,
            [],
        ),
        (
            "p-004",
            "André Robert",
            "Chambre 204",
            79,
            38,
            ["Mobilité réduite", "Aide ponctuelle"],
            date(2026, 8, 25),
            "active",
            None,
            ["chaussage"],
        ),
        (
            "p-005",
            "Colette Richard",
            "Chambre 205",
            88,
            24,
            ["Repères à renforcer"],
            date(2026, 11, 21),
            "active",
            None,
            [],
        ),
        ("p-006", "Paul Durand", "Chambre 206", 76, 12, ["Marche autonome"], date(2026, 11, 29), "active", None, []),
        # Fictional patient without a bed: placed from the plan (POST /api/lits/{bed_id}/affectation).
        ("p-008", "Henri Girard", "Sans chambre", 84, 46, ["Marche hésitante"], date(2026, 12, 4), "active", None, []),
        (
            "p-007",
            "Simone Laurent",
            "Chambre 14",
            90,
            57,
            ["Antécédent de chute", "Vision à surveiller"],
            date(2026, 7, 14),
            "archived",
            date(2026, 11, 27),
            ["accompagnement", "transmissions"],
        ),
    ]
    for patient_id, name, room, age, risk, factors, admitted, patient_status, discharged, actions in examples:
        events = [{"type": "Entrée", "date": admitted.isoformat()}]
        if discharged:
            events.append({"type": "Sortie", "date": discharged.isoformat()})
        session.add(
            Patient(
                id=patient_id,
                name=name,
                room=room,
                age=age,
                status=patient_status,
                active_since=admitted,
                status_events=events,
                factors=factors,
                episodes=[
                    {
                        "admittedAt": admitted.isoformat(),
                        "dischargedAt": discharged.isoformat() if discharged else None,
                        "risk": risk,
                        "riskLevel": niveau_risque(risk),
                        "protocoleMobilite": protocole_par_defaut(niveau_risque(risk)),
                        "protocoleManuel": False,
                        "actions": actions,
                        "assessments": [],
                    }
                ],
            )
        )
    session.flush()
    seed_service(session, assign_demo_patients=True)
    session.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed_demo(session)
    diffuseur.demarrer(asyncio.get_running_loop())
    yield
    diffuseur.arreter()
    engine.dispose()


app = FastAPI(title="Veille API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.include_router(risque_chute_router)
app.include_router(service_router)


def as_patient(patient: Patient) -> PatientOut:
    return PatientOut(
        id=patient.id,
        name=patient.name,
        room=patient.room,
        age=patient.age,
        status=patient.status,
        active_since=patient.active_since,
        status_events=patient.status_events,
        episodes=patient.episodes,
        factors=patient.factors,
    )


def as_patient_profile(profile: PatientProfile | None) -> PatientProfileOut:
    return PatientProfileOut(
        sex=profile.sex if profile else "non-renseigne",
        pathology=profile.pathology if profile else "",
        comments=profile.comments if profile else "",
        emergency_contact_name=profile.emergency_contact_name if profile else "",
        emergency_contact_relation=profile.emergency_contact_relation if profile else "",
        emergency_contact_phone=profile.emergency_contact_phone if profile else "",
        photo_data=profile.photo_data if profile else None,
    )


@app.get("/api/health")
def health(session: Session = Depends(get_session)):
    session.execute(select(Facility.id).limit(1))
    return {"status": "ok"}


@app.get("/api/state", response_model=StateOut)
def get_state(session: Session = Depends(get_session)):
    facility = session.get(Facility, 1)
    if facility is None:
        raise HTTPException(status_code=503, detail="L’établissement de démonstration n’est pas initialisé.")
    patients = session.scalars(select(Patient).order_by(Patient.name)).all()
    return StateOut(facility=facility.name, patients=[as_patient(patient) for patient in patients])


@app.patch("/api/facility", response_model=StateOut)
def update_facility(payload: FacilityUpdate, session: Session = Depends(get_session)):
    facility = session.get(Facility, 1)
    if facility is None:
        raise HTTPException(status_code=503, detail="L’établissement de démonstration n’est pas initialisé.")
    facility.name = payload.facility.strip()
    session.commit()
    return get_state(session)


@app.post("/api/patients", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, session: Session = Depends(get_session)):
    now = date.today()
    episode = {
        "admittedAt": now.isoformat(),
        "dischargedAt": None,
        "risk": payload.risk,
        "actions": [],
        "assessments": [],
    }
    if payload.profil is not None:
        episode["risk"] = estimer_risque_pourcent(payload.profil.vers_patient(payload.age))
        episode["riskSource"] = "modele-ia"
        episode["profil"] = payload.profil.model_dump()
    patient = Patient(
        id=str(uuid4()),
        name=payload.name.strip(),
        room=payload.room.strip(),
        age=payload.age,
        status="active",
        active_since=now,
        factors=[factor.strip() for factor in payload.factors if factor.strip()],
        status_events=[{"type": "Entrée", "date": now.isoformat()}],
        episodes=[episode],
    )
    session.add(patient)
    session.commit()
    session.refresh(patient)
    return as_patient(patient)


@app.get("/api/patients/{patient_id}/profile", response_model=PatientProfileOut)
def get_patient_profile(patient_id: str, session: Session = Depends(get_session)):
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient introuvable.")
    return as_patient_profile(patient.profile)


@app.put("/api/patients/{patient_id}/profile", response_model=PatientProfileOut)
def update_patient_profile(patient_id: str, payload: PatientProfileUpdate, session: Session = Depends(get_session)):
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient introuvable.")
    profile = patient.profile
    if profile is None:
        profile = PatientProfile(patient_id=patient.id)
        patient.profile = profile
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    session.commit()
    return as_patient_profile(profile)


@app.post("/api/patients/{patient_id}/assessments", response_model=PatientOut)
def create_assessment(patient_id: str, payload: AssessmentCreate, session: Session = Depends(get_session)):
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient introuvable.")
    if patient.status != "active":
        raise HTTPException(status_code=409, detail="Une évaluation ne peut être ajoutée qu’à un séjour actif.")
    assessment = payload.assessment
    if assessment.get("type") not in {"entree", "bilan", "sortie"}:
        raise HTTPException(status_code=422, detail="Type d’évaluation invalide.")
    if not isinstance(assessment.get("date"), str):
        raise HTTPException(status_code=422, detail="La date de l’évaluation est obligatoire.")
    try:
        date.fromisoformat(assessment["date"])
    except ValueError as error:
        raise HTTPException(status_code=422, detail="La date de l’évaluation est invalide.") from error
    episode = deepcopy(current_episode(patient))
    episode.setdefault("assessments", []).append(assessment)
    if assessment["type"] == "sortie":
        episode["dischargedAt"] = assessment["date"]
        patient.status = "archived"
        patient.status_events = [*patient.status_events, {"type": "Sortie", "date": assessment["date"]}]
    patient.episodes = [*patient.episodes[:-1], episode]
    session.commit()
    session.refresh(patient)
    return as_patient(patient)


@app.put("/api/patients/{patient_id}/actions", response_model=PatientOut)
def update_actions(patient_id: str, payload: ActionsUpdate, session: Session = Depends(get_session)):
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient introuvable.")
    if patient.status != "active":
        raise HTTPException(status_code=409, detail="Le plan d’actions ne peut être modifié que pour un séjour actif.")
    episode = deepcopy(current_episode(patient))
    episode["actions"] = payload.actions
    patient.episodes = [*patient.episodes[:-1], episode]
    session.commit()
    session.refresh(patient)
    return as_patient(patient)


@app.post("/api/patients/{patient_id}/restore", response_model=PatientOut)
def restore_patient(patient_id: str, session: Session = Depends(get_session)):
    patient = session.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient introuvable.")
    if patient.status != "archived":
        raise HTTPException(status_code=409, detail="Ce patient est déjà actif.")
    now = date.today()
    previous_risk = int(current_episode(patient).get("risk", 0))
    patient.status = "active"
    patient.active_since = now
    patient.status_events = [*patient.status_events, {"type": "Retour", "date": now.isoformat()}]
    patient.episodes = [
        *patient.episodes,
        {"admittedAt": now.isoformat(), "dischargedAt": None, "risk": previous_risk, "actions": [], "assessments": []},
    ]
    session.commit()
    session.refresh(patient)
    return as_patient(patient)


@app.post("/api/demo/reset", response_model=StateOut)
def reset_demo(session: Session = Depends(get_session)):
    vider_service(session)
    session.query(PatientProfile).delete()
    session.query(Patient).delete()
    session.query(Facility).delete()
    session.commit()
    seed_demo(session)
    publier({"type": "service.modifie"})
    return get_state(session)
