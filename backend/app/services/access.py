from collections.abc import Mapping

from sqlalchemy.orm import Session

from app.models import Application, User
from app.models.enums import Role, Status
from app.repositories import applications, assignments
from app.schemas.applications import AllowedAction
from app.security.permissions import Capability, role_can
from app.services.workflow_rules import (
    AI_STATUSES,
    EDIT_STATUSES,
    UPLOAD_STATUSES,
    VERIFY_STATUSES,
    workflow_actions,
)
from app.utils.errors import AppError


def ensure_capability(user: User, capability: Capability) -> None:
    if not role_can(user.role, capability):
        raise AppError(403, "ROLE_NOT_PERMITTED", "Your role does not permit this action.")


def ensure_assigned(db: Session, user: User, application_id: int) -> None:
    """Call inside the write transaction, so the assignment cannot change before the action."""
    if assignments.active_assignee_id(db, application_id) != user.id:
        raise AppError(403, "NOT_ASSIGNED", "This application is not assigned to you.")


def invalid_transition() -> AppError:
    return AppError(
        409, "INVALID_TRANSITION", "This action is not available in the application's current status."
    )


def ensure_version(application: Application, version: int) -> None:
    if application.version != version:
        raise AppError(
            409,
            "STALE_VERSION",
            "This application changed after you opened it. Review the latest version and try again.",
        )


def get_application(db: Session, application_id: int) -> Application:
    application = applications.get(db, application_id)
    if application is None:
        raise AppError(404, "NOT_FOUND", "The application was not found.")
    return application


def get_for_change(
    db: Session,
    user: User,
    application_id: int,
    capability: Capability,
    statuses: Mapping[Role, tuple[Status, ...]],
) -> Application:
    """Load an application for a record change, checking role, status and assignment."""
    ensure_capability(user, capability)
    application = get_application(db, application_id)
    if not any(application.status in allowed for allowed in statuses.values()):
        raise invalid_transition()
    ensure_assigned(db, user, application_id)
    if application.status not in statuses.get(Role(user.role), ()):
        raise invalid_transition()
    return application


def allowed_actions(user: User, status: str, assignee_id: int | None) -> list[AllowedAction]:
    if assignee_id != user.id:
        return []
    actions = [AllowedAction(action.value) for action in workflow_actions(user.role, status)]
    role = Role(user.role)
    for action, statuses in (
        (AllowedAction.EDIT, EDIT_STATUSES),
        (AllowedAction.UPLOAD_DOCUMENT, UPLOAD_STATUSES),
        (AllowedAction.VERIFY_DOCUMENT, VERIFY_STATUSES),
        (AllowedAction.USE_AI, AI_STATUSES),
    ):
        if status in statuses.get(role, ()):
            actions.append(action)
    return actions
