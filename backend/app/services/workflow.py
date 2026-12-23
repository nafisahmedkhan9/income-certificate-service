"""Executes workflow actions.

Every function runs in one write transaction. BEGIN IMMEDIATE holds the write lock from the first
read, so two officers, tabs or clicks cannot both act on the same version.
"""

from sqlalchemy.orm import Session

from app.models import Application, ApplicationCorrection, User
from app.models.enums import EventAction, Role, Status, VerificationStatus
from app.repositories import assignments, events, users
from app.schemas.applications import DecisionRequest, ReasonRequest, ResubmitRequest
from app.security.permissions import Capability
from app.services import access, checklist
from app.services import settings as settings_service
from app.services.applications import apply_changes
from app.services.deadline import compute_due_at
from app.services.workflow_rules import TRANSITIONS, Transition
from app.utils.errors import AppError
from app.utils.time import utc_now


def start_review(db: Session, user: User, application_id: int, version: int) -> None:
    application, transition = _begin(db, user, application_id, EventAction.START_REVIEW, version)
    _finish(db, user, application, transition, EventAction.START_REVIEW)


def forward(db: Session, user: User, application_id: int, data: DecisionRequest) -> None:
    _decide(db, user, application_id, EventAction.FORWARD, data)


def approve(db: Session, user: User, application_id: int, data: DecisionRequest) -> None:
    _decide(db, user, application_id, EventAction.APPROVE, data)


def reject(db: Session, user: User, application_id: int, data: ReasonRequest) -> None:
    application, transition = _begin(db, user, application_id, EventAction.REJECT, data.version)
    _finish(db, user, application, transition, EventAction.REJECT, remarks=data.reason)


def return_for_correction(
    db: Session, user: User, application_id: int, data: ReasonRequest
) -> None:
    application, transition = _begin(db, user, application_id, EventAction.RETURN, data.version)
    correction = ApplicationCorrection(
        application_id=application.id,
        requested_by=user.id,
        returned_from=application.status,
        correction_reason=data.reason,
        created_at=utc_now(),
    )
    db.add(correction)
    db.flush()
    _finish(
        db, user, application, transition, EventAction.RETURN,
        remarks=data.reason, correction_id=correction.id,
    )


def resubmit(db: Session, user: User, application_id: int, data: ResubmitRequest) -> None:
    """Record the applicant's corrections. The application is then verified from the start."""
    application, _ = _begin(db, user, application_id, EventAction.RESUBMIT, data.version)
    now = utc_now()
    correction = next(c for c in application.corrections if c.resubmitted_at is None)
    if data.changes is not None:
        apply_changes(db, user, application, data.changes)
    correction.resubmitted_at = now
    correction.resubmitted_by = user.id
    correction.resubmission_remarks = data.remarks
    for document in application.documents:
        if document.is_current:
            document.verification_status = VerificationStatus.PENDING.value
            document.verified_by = document.verified_at = document.remarks = None
    settings = settings_service.load(db)
    if settings.deadline_on_resubmission == "restart":
        application.due_at = compute_due_at(now, settings)

    application.status = Status.CLERK_REVIEW.value
    application.version += 1
    application.updated_at = now
    events.record(
        db, application, user, EventAction.RESUBMIT, now,
        from_status=Status.RETURNED, to_status=Status.RESUBMITTED,
        remarks=data.remarks, correction_id=correction.id,
    )
    events.record(
        db, application, user, EventAction.ACCEPT_RESUBMISSION, now,
        from_status=Status.RESUBMITTED, to_status=Status.CLERK_REVIEW,
        correction_id=correction.id,
    )
    db.commit()


def _decide(
    db: Session, user: User, application_id: int, action: EventAction, data: DecisionRequest
) -> None:
    application, transition = _begin(db, user, application_id, action, data.version)
    unresolved = checklist.unresolved_items(application, settings_service.load(db))
    if unresolved and not data.acknowledge_unresolved:
        raise AppError(
            409,
            "UNRESOLVED_ITEMS",
            "Some document categories are not verified. Confirm that you want to continue.",
            unresolved,
        )
    details = {"acknowledged_unresolved": [i["category"] for i in unresolved]} if unresolved else None
    _finish(db, user, application, transition, action, remarks=data.remarks, details=details)


def _begin(
    db: Session, user: User, application_id: int, action: EventAction, version: int
) -> tuple[Application, Transition]:
    access.ensure_capability(user, Capability(action.value))
    application = access.get_application(db, application_id)
    transition = TRANSITIONS.get((action, Status(application.status)))
    if transition is None:
        raise access.invalid_transition()
    if transition.role != user.role:
        raise AppError(403, "NOT_ASSIGNED", "This application is not at your stage.")
    access.ensure_assigned(db, user, application_id)
    access.ensure_version(application, version)
    return application, transition


def _finish(
    db: Session,
    user: User,
    application: Application,
    transition: Transition,
    action: EventAction,
    *,
    remarks: str | None = None,
    correction_id: int | None = None,
    details: dict | None = None,
) -> None:
    """Change status and assignment, record the event, and commit it all together."""
    now, old = utc_now(), application.status
    application.status = transition.to_status.value
    application.version += 1
    application.updated_at = now
    if transition.next_role is None:
        application.decided_at = now
        assignments.end_active(db, application.id, now)
    elif transition.next_role != user.role:
        receiver = _receiver(db, application.id, transition.next_role)
        assignments.assign(db, application.id, to=receiver.id, by=user.id, at=now)
    events.record(
        db, application, user, action, now,
        from_status=old, to_status=transition.to_status,
        remarks=remarks, correction_id=correction_id, details=details,
    )
    db.commit()


def _receiver(db: Session, application_id: int, role: Role) -> User:
    receiver = users.last_active_clerk(db, application_id) if role is Role.CLERK else None
    receiver = receiver or users.least_busy(db, role.value)
    if receiver is None:
        raise AppError(
            409, "NO_OFFICER_AVAILABLE", "No active officer is available for the next stage."
        )
    return receiver
