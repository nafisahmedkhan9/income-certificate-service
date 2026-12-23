from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ApplicationAssignment


def active(db: Session, application_id: int) -> ApplicationAssignment | None:
    return db.scalar(
        select(ApplicationAssignment).where(
            ApplicationAssignment.application_id == application_id,
            ApplicationAssignment.is_active == 1,
        )
    )


def active_assignee_id(db: Session, application_id: int) -> int | None:
    assignment = active(db, application_id)
    return assignment.assigned_to if assignment else None


def end_active(db: Session, application_id: int, at: datetime) -> None:
    if assignment := active(db, application_id):
        assignment.is_active = 0
        assignment.ended_at = at
        db.flush()  # before any new active row, which must be unique


def assign(db: Session, application_id: int, *, to: int, by: int, at: datetime) -> None:
    end_active(db, application_id, at)
    db.add(
        ApplicationAssignment(
            application_id=application_id, assigned_to=to, assigned_by=by, assigned_at=at
        )
    )
