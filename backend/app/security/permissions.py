"""Which role may use which capability. This is the only place roles are granted anything.

Whether an action also fits the application's status and assignee is checked separately:
see app/services/access.py and docs/ARCHITECTURE.md sections 3 and 4.
"""

from enum import StrEnum

from app.models.enums import Role


class Capability(StrEnum):
    VIEW_APPLICATIONS = "view_applications"
    REGISTER_APPLICATION = "register_application"
    EDIT_APPLICATION = "edit_application"
    UPLOAD_DOCUMENT = "upload_document"
    VERIFY_DOCUMENT = "verify_document"
    START_REVIEW = "start_review"
    FORWARD = "forward"
    RETURN = "return"
    RESUBMIT = "resubmit"
    APPROVE = "approve"
    REJECT = "reject"
    USE_AI = "use_ai"
    ADMINISTER = "administer"


_COMMON = {Capability.VIEW_APPLICATIONS, Capability.RETURN, Capability.USE_AI}

ROLE_CAPABILITIES: dict[Role, frozenset[Capability]] = {
    Role.CLERK: frozenset(
        _COMMON
        | {
            Capability.REGISTER_APPLICATION,
            Capability.EDIT_APPLICATION,
            Capability.UPLOAD_DOCUMENT,
            Capability.VERIFY_DOCUMENT,
            Capability.START_REVIEW,
            Capability.FORWARD,
            Capability.RESUBMIT,
        }
    ),
    Role.REVIEWER: frozenset(_COMMON | {Capability.VERIFY_DOCUMENT, Capability.FORWARD}),
    Role.OFFICER: frozenset(
        _COMMON | {Capability.APPROVE, Capability.REJECT, Capability.ADMINISTER}
    ),
}


def role_can(role: str, capability: Capability) -> bool:
    return capability in ROLE_CAPABILITIES[Role(role)]
