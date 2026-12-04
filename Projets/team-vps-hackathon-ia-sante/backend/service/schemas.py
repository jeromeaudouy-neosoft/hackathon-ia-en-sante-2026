"""Pydantic schemas of the ward service. Fields are exposed in camelCase (aliases).

Shared, additive (AGENTS.md): each track adds its own schemas; the plan models mirror
frontend/src/lib/plan/types.ts."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from .protocole import NiveauRisque, ProtocoleMobilite


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# Floor plan (D6, D17), as frontend/src/lib/plan/types.ts.
Side = Literal["top", "bottom", "left", "right"]
ZoneKind = Literal["couloir", "poste-de-soins", "sanitaires", "reserve", "autre"]


class BedSection(CamelModel):
    id: str = Field(min_length=1, max_length=64)


class Room(CamelModel):
    id: str = Field(min_length=1, max_length=64)
    number: str = Field(min_length=1, max_length=16)
    x: float
    y: float
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    door: Side
    beds: list[BedSection] = Field(min_length=1)


class Zone(CamelModel):
    id: str = Field(min_length=1, max_length=64)
    kind: ZoneKind
    label: str = Field(max_length=80)
    x: float
    y: float
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class FloorPlan(CamelModel):
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    grid_size: float = Field(gt=0)
    zones: list[Zone]
    rooms: list[Room]


# Ward snapshot, GET /api/service.
class EtageOut(CamelModel):
    id: int
    name: str
    sector: str
    care_setting: str
    version: int
    layout: FloorPlan


class PatientServiceOut(CamelModel):
    id: str
    name: str
    age: int
    bed_id: str | None  # null: active patient without a bed (created from /suivi)
    active_since: date
    risk: int | None
    risk_level: NiveauRisque | None
    protocole_mobilite: ProtocoleMobilite
    admission: dict[str, Any] | None  # US 3.1 answers, filled from step B3
    notes: list[dict[str, Any]]  # clinical notes {at, text}, from step B4


class AlerteOut(CamelModel):
    id: int
    seq: int
    code: str  # "ALERT-07"
    bed_id: str
    patient_id: str
    source: Literal["capteur", "simulation"]
    status: Literal["active", "resolue"]
    created_at: datetime
    resolved_at: datetime | None
    resolution: Literal["acquittee", "sortie"] | None


# Bed-exit events (D9): sensor and simulator bodies, and the answer to an ignored event.
class SortieLitIn(CamelModel):
    bed_id: str = Field(min_length=1, max_length=64)


class SimulationSortieLitIn(CamelModel):
    bed_id: str | None = Field(default=None, min_length=1, max_length=64)  # None: the backend picks a bed


class AlerteIgnoreeOut(CamelModel):
    ignoree: Literal["lit-vide", "sans-surveillance", "alerte-deja-active"]


class ServiceOut(CamelModel):
    floor: EtageOut
    patients: list[PatientServiceOut]
    alerts: list[AlerteOut]  # active alerts only
