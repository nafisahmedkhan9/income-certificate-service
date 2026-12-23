import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Row, select
from sqlalchemy.orm import Session

from app.models import Application, User, WorkflowEvent
from app.models.enums import EventAction, EventCategory, Status


def record(
    db: Session,
    application: Application,
    actor: User,
    action: EventAction,
    at: datetime,
    *,
    category: EventCategory = EventCategory.WORKFLOW,
    from_status: Status | str | None = None,
    to_status: Status | str | None = None,
    remarks: str | None = None,
    correction_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Add an audit event. Without statuses, the event did not change the status."""
    db.add(
        WorkflowEvent(
            application_id=application.id,
            category=category.value,
            action=action.value,
            actor_id=actor.id,
            actor_name=actor.name,
            actor_role=actor.role,
            from_status=str(from_status or application.status) if action != "submit" else None,
            to_status=str(to_status or application.status),
            remarks=remarks,
            correction_id=correction_id,
            details_json=json.dumps(details, ensure_ascii=False) if details else None,
            created_at=at,
        )
    )
    db.flush()  # keeps ids in the order things happened


def history(
    db: Session, application_id: int, category: EventCategory | None = None
) -> Sequence[Row]:
    statement = (
        select(WorkflowEvent, User.name_mr)
        .join(User, User.id == WorkflowEvent.actor_id)
        .where(WorkflowEvent.application_id == application_id)
        .order_by(WorkflowEvent.id)
    )
    if category:
        statement = statement.where(WorkflowEvent.category == category.value)
    return db.execute(statement).all()
