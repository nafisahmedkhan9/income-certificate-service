from sqlalchemy.orm import Session

from app.models import Application, Document
from app.models.enums import Purpose, VerificationStatus
from app.schemas.applications import ChecklistState
from app.schemas.settings import ChecklistCategory, Condition, SystemSettings
from app.utils.time import utc_now

RESOLVED = (VerificationStatus.VERIFIED, VerificationStatus.NOT_APPLICABLE)


def required_categories(
    settings: SystemSettings, *, purpose: str, applicant_is_minor: bool
) -> list[ChecklistCategory]:
    """Document categories this application needs. Absence never means automatic rejection."""
    applies = {
        Condition.ALWAYS: True,
        Condition.APPLICANT_IS_MINOR: applicant_is_minor,
        Condition.MEDICAL_PURPOSE: purpose == Purpose.MEDICAL,
        Condition.OPTIONAL: False,
    }
    return [c for c in settings.document_checklist if applies[c.required_when]]


def required_codes(application: Application, settings: SystemSettings) -> set[str]:
    required = required_categories(
        settings,
        purpose=application.purpose,
        applicant_is_minor=bool(application.applicant_is_minor),
    )
    return {c.code.value for c in required}


def state_of(documents: list[Document]) -> ChecklistState:
    """State of one category, given its current documents."""
    if any(d.verification_status in RESOLVED for d in documents):
        return ChecklistState.RESOLVED
    if any(d.stored_name for d in documents):
        return ChecklistState.UNRESOLVED
    return ChecklistState.MISSING


def unresolved_items(application: Application, settings: SystemSettings) -> list[dict[str, str]]:
    """Required categories that no officer has resolved, for explicit acknowledgement."""
    items = []
    for code in sorted(required_codes(application, settings)):
        documents = [d for d in application.documents if d.is_current and d.category == code]
        state = state_of(documents)
        if state is not ChecklistState.RESOLVED:
            items.append({"category": code, "state": state.value})
    return items


def add_missing_slots(db: Session, application: Application, settings: SystemSettings) -> None:
    """Give each required category an entry, so it can be filled or marked not applicable."""
    present = {d.category for d in application.documents if d.is_current}
    for code in required_codes(application, settings) - present:
        application.documents.append(Document(category=code, created_at=utc_now()))
    db.flush()
