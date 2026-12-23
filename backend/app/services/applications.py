import json
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import Row
from sqlalchemy.orm import Session

from app.models import Application, Document, FamilyMember, User
from app.models.enums import EventAction, EventCategory, Status
from app.repositories import applications as repo
from app.repositories import assignments, events, users
from app.repositories.applications import Clock, Filters
from app.schemas.applications import (
    STAGE_OF,
    ApplicationChanges,
    ApplicationCreate,
    ApplicationDetail,
    ApplicationPage,
    ApplicationSummary,
    ApplicationUpdate,
    ChecklistItem,
    CorrectionOut,
    DocumentOut,
    EventOut,
    FamilyMemberOut,
    OfficerOut,
)
from app.schemas.dashboard import DashboardSummary, MyCounts, OfficeCounts
from app.schemas.settings import SystemSettings
from app.security.permissions import Capability
from app.services import access, checklist
from app.services import settings as settings_service
from app.services.deadline import compute_due_at
from app.services.workflow_rules import EDIT_STATUSES
from app.utils.time import IST, utc_now


def make_clock(settings: SystemSettings) -> Clock:
    now = utc_now()
    return Clock(now=now, due_soon_until=now + timedelta(days=settings.due_soon_days))


def day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=IST).astimezone(UTC)


def officer_out(user: User | None) -> OfficerOut | None:
    if user is None:
        return None
    return OfficerOut(id=user.id, name=user.name, name_mr=user.name_mr, role=user.role)


def _summary_values(row: Row, now: datetime) -> dict[str, Any]:
    app: Application = row.Application
    until = app.decided_at or now
    days = (until.astimezone(IST).date() - app.submitted_at.astimezone(IST).date()).days
    return {
        "id": app.id,
        "reference_number": app.reference_number,
        "applicant_name": app.applicant_name,
        "village": app.village,
        "taluka": app.taluka,
        "purpose": app.purpose,
        "annual_family_income": app.annual_family_income,
        "status": app.status,
        "stage": STAGE_OF[Status(app.status)],
        "priority": row.priority,
        "submitted_at": app.submitted_at,
        "due_at": app.due_at,
        "decided_at": app.decided_at,
        "days_pending": days,
        "assigned_to": officer_out(row.User),
        "last_remarks": row.last_remarks,
    }


def search(
    db: Session, filters: Filters, *, sort: str, page: int, page_size: int
) -> ApplicationPage:
    clock = make_clock(settings_service.load(db))
    rows, total = repo.search(
        db, filters, clock, sort=sort, limit=page_size, offset=(page - 1) * page_size
    )
    return ApplicationPage(
        items=[ApplicationSummary(**_summary_values(r, clock.now)) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def priority_queue(db: Session, user: User, limit: int) -> list[ApplicationSummary]:
    clock = make_clock(settings_service.load(db))
    rows, _ = repo.search(
        db, Filters(assigned_to=user.id), clock, sort="priority", limit=limit
    )
    return [ApplicationSummary(**_summary_values(r, clock.now)) for r in rows]


def dashboard_summary(db: Session, user: User) -> DashboardSummary:
    row = repo.counts(db, user.id, make_clock(settings_service.load(db)))
    return DashboardSummary(
        office=OfficeCounts(**{k: getattr(row, k) for k in OfficeCounts.model_fields}),
        mine=MyCounts(**{k: getattr(row, f"my_{k}") for k in MyCounts.model_fields}),
    )


def document_out(document: Document, officers: dict[int, User]) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        application_id=document.application_id,
        category=document.category,
        document_type=document.document_type,
        file_name=document.file_name,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        has_file=document.stored_name is not None,
        is_current=bool(document.is_current),
        verification_status=document.verification_status,
        remarks=document.remarks,
        uploaded_at=document.uploaded_at,
        verified_by=officer_out(officers.get(document.verified_by)),
        verified_at=document.verified_at,
    )


def checklist_out(
    application: Application,
    settings: SystemSettings,
    officers: dict[int, User],
    *,
    include_replaced: bool = False,
) -> list[ChecklistItem]:
    required = checklist.required_codes(application, settings)
    items = []
    for category in settings.document_checklist:
        code = category.code.value
        in_category = sorted(
            (d for d in application.documents if d.category == code), key=lambda d: d.id
        )
        current = [d for d in in_category if d.is_current]
        shown = in_category if include_replaced else current
        if code not in required:
            shown = [d for d in shown if d.stored_name]  # hide slots that no longer apply
        items.append(
            ChecklistItem(
                category=code,
                required=code in required,
                state=checklist.state_of(current),
                accepted_types=category.accepted_types,
                documents=[document_out(d, officers) for d in shown],
            )
        )
    return items


def get_detail(db: Session, user: User, application_id: int) -> ApplicationDetail:
    settings = settings_service.load(db)
    clock = make_clock(settings)
    row = repo.get_summary(db, application_id, clock)
    if row is None:
        access.get_application(db, application_id)  # raises NOT_FOUND
    app: Application = row.Application
    officers = users.by_ids(
        db, [d.verified_by for d in app.documents] + [c.requested_by for c in app.corrections]
    )
    return ApplicationDetail(
        **_summary_values(row, clock.now),
        version=app.version,
        applicant_address=app.applicant_address,
        district=app.district,
        income_year=app.income_year,
        family_size=app.family_size,
        purpose_details=app.purpose_details,
        applicant_category=app.applicant_category,
        applicant_is_minor=bool(app.applicant_is_minor),
        payment_reference=app.payment_reference,
        family_members=[
            FamilyMemberOut(
                id=m.id,
                name=m.name,
                relationship=m.relationship_,
                occupation=m.occupation,
                annual_income=m.annual_income,
                income_source=m.income_source,
            )
            for m in sorted(app.family_members, key=lambda m: m.id)
        ],
        checklist=checklist_out(app, settings, officers),
        corrections=[
            CorrectionOut(
                id=c.id,
                returned_from=c.returned_from,
                correction_reason=c.correction_reason,
                requested_by=officer_out(officers[c.requested_by]),
                created_at=c.created_at,
                resubmitted_at=c.resubmitted_at,
                resubmission_remarks=c.resubmission_remarks,
            )
            for c in sorted(app.corrections, key=lambda c: c.id)
        ],
        allowed_actions=access.allowed_actions(user, app.status, row.User.id if row.User else None),
    )


def get_history(
    db: Session, application_id: int, category: EventCategory | None
) -> list[EventOut]:
    access.get_application(db, application_id)
    return [
        EventOut(
            id=event.id,
            category=event.category,
            action=event.action,
            actor_name=event.actor_name,
            actor_name_mr=name_mr,
            actor_role=event.actor_role,
            from_status=event.from_status,
            to_status=event.to_status,
            remarks=event.remarks,
            correction_id=event.correction_id,
            details=json.loads(event.details_json) if event.details_json else None,
            created_at=event.created_at,
        )
        for event, name_mr in events.history(db, application_id, category)
    ]


def _family_rows(members: list[dict[str, Any]]) -> list[FamilyMember]:
    return [
        FamilyMember(relationship_=m["relationship"], **{k: v for k, v in m.items() if k != "relationship"})
        for m in members
    ]


def register(db: Session, user: User, data: ApplicationCreate) -> int:
    """Record an application received through an existing channel. The clerk receives it."""
    access.ensure_capability(user, Capability.REGISTER_APPLICATION)
    now = utc_now()
    settings = settings_service.load(db)
    values = data.model_dump(mode="json", exclude={"family_members"})
    values["applicant_is_minor"] = int(values["applicant_is_minor"])
    application = Application(
        **values,
        reference_number=f"DEMO-INC-{now.astimezone(IST).year}-{repo.next_number(db):04d}",
        status=Status.SUBMITTED.value,
        submitted_at=now,
        due_at=compute_due_at(now, settings),
        created_at=now,
        updated_at=now,
    )
    application.family_members = _family_rows(
        data.model_dump(mode="json")["family_members"]
    )
    db.add(application)
    db.flush()
    checklist.add_missing_slots(db, application, settings)
    assignments.assign(db, application.id, to=user.id, by=user.id, at=now)
    events.record(
        db, application, user, EventAction.SUBMIT, now,
        details={"missing_categories": sorted(checklist.required_codes(application, settings))},
    )
    db.commit()
    return application.id


def update(db: Session, user: User, application_id: int, data: ApplicationUpdate) -> None:
    application = access.get_for_change(
        db, user, application_id, Capability.EDIT_APPLICATION, EDIT_STATUSES
    )
    access.ensure_version(application, data.version)
    if apply_changes(db, user, application, data):
        application.version += 1
    db.commit()


def apply_changes(
    db: Session, user: User, application: Application, data: ApplicationChanges
) -> bool:
    """Apply the provided fields and record old and new values. The caller commits."""
    requested = data.model_dump(mode="json", exclude_unset=True, exclude={"version"})
    changes: dict[str, dict[str, Any]] = {}
    new_family = requested.pop("family_members", None)
    for name, new in requested.items():
        old = getattr(application, name)
        if name == "applicant_is_minor":
            old = bool(old)
        if old != new:
            changes[name] = {"old": old, "new": new}
            setattr(application, name, int(new) if name == "applicant_is_minor" else new)
    if new_family is not None:
        old_family = [
            {
                "name": m.name,
                "relationship": m.relationship_,
                "occupation": m.occupation,
                "annual_income": m.annual_income,
                "income_source": m.income_source,
            }
            for m in sorted(application.family_members, key=lambda m: m.id)
        ]
        if old_family != new_family:
            changes["family_members"] = {"old": old_family, "new": new_family}
            for member in list(application.family_members):
                db.delete(member)
            db.flush()
            db.expire(application, ["family_members"])
            application.family_members.extend(_family_rows(new_family))
    if not changes:
        return False
    db.flush()
    checklist.add_missing_slots(db, application, settings_service.load(db))
    events.record(
        db, application, user, EventAction.APPLICATION_UPDATED, utc_now(),
        category=EventCategory.RECORD, details={"changes": changes},
    )
    return True

