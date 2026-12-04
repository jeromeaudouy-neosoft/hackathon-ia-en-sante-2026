"""Demo data of the ward service, called by main.seed_demo and POST /api/demo/reset."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from db import Patient

from .modeles import Alert, BedAssignment, Floor
from .plan import charger_plan_defaut

# Active demo patients (main.seed_demo) and their beds: one per room.
LITS_DEMO = {
    "p-001": "bed-201-a",
    "p-002": "bed-202-a",
    "p-003": "bed-203-b",
    "p-004": "bed-204-a",
    "p-005": "bed-205-b",
    "p-006": "bed-206-b",
}


def seed_service(session: Session, *, assign_demo_patients: bool) -> None:
    """Add the demo floor when there is none; place the demo patients when asked."""
    if session.scalar(select(Floor.id).limit(1)) is None:
        session.add(
            Floor(
                id=1,
                name="Étage 2",
                sector="Ortho & gériatrie",
                care_setting="hospitalisation",
                layout=charger_plan_defaut(),
                version=1,
            )
        )
    if assign_demo_patients:
        for patient_id, bed_id in LITS_DEMO.items():
            if session.get(Patient, patient_id) is not None and session.get(BedAssignment, bed_id) is None:
                session.add(BedAssignment(bed_id=bed_id, patient_id=patient_id))


def vider_service(session: Session) -> None:
    """Delete the ward service's rows, children before parents (before the patients)."""
    session.execute(delete(Alert))
    session.execute(delete(BedAssignment))
    session.execute(delete(Floor))
