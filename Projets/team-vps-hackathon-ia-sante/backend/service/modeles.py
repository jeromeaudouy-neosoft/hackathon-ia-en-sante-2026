"""Tables of the ward service, created by create_all (no migrations: new tables only).

Shared, additive (AGENTS.md): each track adds its own tables here and changes another
track's only with its agreement."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class Floor(Base):
    """One floor and its plan, stored as one JSON document (D6)."""

    __tablename__ = "floors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    sector: Mapped[str] = mapped_column(String(120), nullable=False)
    care_setting: Mapped[str] = mapped_column(String(20), nullable=False)  # hospitalisation, domicile
    layout: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)  # FloorPlan document
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class BedAssignment(Base):
    """One patient per bed and one bed per patient (D7)."""

    __tablename__ = "bed_assignments"

    bed_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), unique=True, nullable=False)


class Alert(Base):
    """A bed-exit alert, shown as ALERT-{seq:02d} (D7, D9)."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    seq: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    bed_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # capteur, simulation
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # active, resolue
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution: Mapped[str | None] = mapped_column(String(20), nullable=True)  # acquittee, sortie


def code_alerte(seq: int) -> str:
    """Code shown for an alert: 7 → "ALERT-07"."""
    return f"ALERT-{seq:02d}"
