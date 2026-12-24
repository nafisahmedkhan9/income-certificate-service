"""The workflow state machine as data. No database access."""

from dataclasses import dataclass

from app.models.enums import EventAction, Role, Status


@dataclass(frozen=True)
class Transition:
    role: Role
    to_status: Status
    next_role: Role | None  # who receives the application; None closes it


TRANSITIONS: dict[tuple[EventAction, Status], Transition] = {
    (EventAction.START_REVIEW, Status.SUBMITTED): Transition(
        Role.CLERK, Status.CLERK_REVIEW, Role.CLERK
    ),
    (EventAction.FORWARD, Status.CLERK_REVIEW): Transition(
        Role.CLERK, Status.REVIEWER_REVIEW, Role.REVIEWER
    ),
    (EventAction.FORWARD, Status.REVIEWER_REVIEW): Transition(
        Role.REVIEWER, Status.FINAL_REVIEW, Role.OFFICER
    ),
    (EventAction.RETURN, Status.CLERK_REVIEW): Transition(
        Role.CLERK, Status.RETURNED, Role.CLERK
    ),
    (EventAction.RETURN, Status.REVIEWER_REVIEW): Transition(
        Role.REVIEWER, Status.RETURNED, Role.CLERK
    ),
    (EventAction.RETURN, Status.FINAL_REVIEW): Transition(
        Role.OFFICER, Status.RETURNED, Role.CLERK
    ),
    (EventAction.RESUBMIT, Status.RETURNED): Transition(
        Role.CLERK, Status.CLERK_REVIEW, Role.CLERK
    ),
    (EventAction.APPROVE, Status.FINAL_REVIEW): Transition(Role.OFFICER, Status.APPROVED, None),
    (EventAction.REJECT, Status.FINAL_REVIEW): Transition(Role.OFFICER, Status.REJECTED, None),
}

# Statuses in which the assigned officer of a given role may change records.
EDIT_STATUSES = {Role.CLERK: (Status.CLERK_REVIEW,)}
UPLOAD_STATUSES = {Role.CLERK: (Status.CLERK_REVIEW, Status.RETURNED)}
VERIFY_STATUSES = {
    Role.CLERK: (Status.CLERK_REVIEW,),
    Role.REVIEWER: (Status.REVIEWER_REVIEW,),
}
# Each officer may ask for AI assistance only while the application is at their own stage.
AI_STATUSES = {
    Role.CLERK: (Status.CLERK_REVIEW,),
    Role.REVIEWER: (Status.REVIEWER_REVIEW,),
    Role.OFFICER: (Status.FINAL_REVIEW,),
}


def workflow_actions(role: str, status: str) -> list[EventAction]:
    return [
        action
        for (action, from_status), transition in TRANSITIONS.items()
        if from_status == status and transition.role == role
    ]
