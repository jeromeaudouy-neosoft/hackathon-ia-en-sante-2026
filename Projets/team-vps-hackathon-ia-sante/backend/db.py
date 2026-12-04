"""Database layer shared by main.py and the backend packages (service/): engine, session,
declarative base and the original tables. Packages import from here, never from main."""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import date
from typing import Any

from sqlalchemy import JSON, Date, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://veille:veille@localhost:5432/veille",
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Facility(Base):
    __tablename__ = "facilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(120), nullable=False)


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    room: Mapped[str] = mapped_column(String(80), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    active_since: Mapped[date] = mapped_column(Date, nullable=False)
    status_events: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    episodes: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    factors: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    profile: Mapped[PatientProfile | None] = relationship(
        back_populates="patient", cascade="all, delete-orphan", uselist=False
    )


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), primary_key=True)
    sex: Mapped[str] = mapped_column(String(24), nullable=False, default="non-renseigne")
    pathology: Mapped[str] = mapped_column(Text, nullable=False, default="")
    comments: Mapped[str] = mapped_column(Text, nullable=False, default="")
    emergency_contact_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    emergency_contact_relation: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    emergency_contact_phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    photo_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    patient: Mapped[Patient] = relationship(back_populates="profile")


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
