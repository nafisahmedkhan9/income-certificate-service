"""Application queries. Priority is computed here because it changes as time passes."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, Row, Select, and_, case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Application, ApplicationAssignment, User, WorkflowEvent
from app.models.enums import CLOSED_STATUSES, EventCategory, Status
from app.schemas.applications import Priority

PENDING_STATUSES = (
    Status.SUBMITTED,
    Status.CLERK_REVIEW,
    Status.REVIEWER_REVIEW,
    Status.FINAL_REVIEW,
)


@dataclass(frozen=True)
class Clock:
    """The moments that separate overdue, due soon and normal."""

    now: datetime
    due_soon_until: datetime


@dataclass(frozen=True)
class Filters:
    q: str | None = None
    statuses: Sequence[Status] = ()
    taluka: str | None = None
    village: str | None = None
    priority: Priority | None = None
    submitted_from: datetime | None = None
    submitted_before: datetime | None = None
    due_from: datetime | None = None
    due_before: datetime | None = None
    assigned_to: int | None = None


def _priority(clock: Clock) -> ColumnElement[str]:
    return case(
        (Application.status.in_(CLOSED_STATUSES), Priority.CLOSED.value),
        (Application.due_at < clock.now, Priority.OVERDUE.value),
        (Application.due_at <= clock.due_soon_until, Priority.DUE_SOON.value),
        else_=Priority.NORMAL.value,
    )


def _conditions(filters: Filters, clock: Clock) -> list[ColumnElement[bool]]:
    a, conditions = Application, []
    if filters.q:
        conditions.append(
            or_(
                a.applicant_name.contains(filters.q, autoescape=True),
                a.reference_number.contains(filters.q, autoescape=True),
            )
        )
    if filters.statuses:
        conditions.append(a.status.in_(filters.statuses))
    if filters.taluka:
        conditions.append(a.taluka == filters.taluka)
    if filters.village:
        conditions.append(a.village == filters.village)
    if filters.priority:
        conditions.append(_priority(clock) == filters.priority.value)
    if filters.submitted_from:
        conditions.append(a.submitted_at >= filters.submitted_from)
    if filters.submitted_before:
        conditions.append(a.submitted_at < filters.submitted_before)
    if filters.due_from:
        conditions.append(a.due_at >= filters.due_from)
    if filters.due_before:
        conditions.append(a.due_at < filters.due_before)
    if filters.assigned_to:
        conditions.append(ApplicationAssignment.assigned_to == filters.assigned_to)
    return conditions


def _with_assignee(statement: Select) -> Select:
    return statement.outerjoin(
        ApplicationAssignment,
        and_(
            ApplicationAssignment.application_id == Application.id,
            ApplicationAssignment.is_active == 1,
        ),
    ).outerjoin(User, User.id == ApplicationAssignment.assigned_to)


def _summary_statement(clock: Clock) -> Select:
    last_remarks = (
        select(WorkflowEvent.remarks)
        .where(
            WorkflowEvent.application_id == Application.id,
            WorkflowEvent.category == EventCategory.WORKFLOW,
            WorkflowEvent.remarks.is_not(None),
        )
        .order_by(WorkflowEvent.id.desc())
        .limit(1)
        .correlate(Application)
        .scalar_subquery()
    )
    return _with_assignee(
        select(
            Application, User, _priority(clock).label("priority"), last_remarks.label("last_remarks")
        )
    )


def _order(sort: str, clock: Clock) -> list[ColumnElement]:
    a = Application
    if sort != "priority":
        column = getattr(a, sort.lstrip("-"))
        return [column.desc() if sort.startswith("-") else column, a.id]
    priority = _priority(clock)
    rank = case(
        (a.status.in_(CLOSED_STATUSES), 5),
        (a.status == Status.RETURNED, 4),
        (priority == Priority.OVERDUE.value, 1),
        (priority == Priority.DUE_SOON.value, 2),
        else_=3,
    )
    # Deadline order, except that ordinary pending work is oldest first.
    return [rank, case((rank == 3, a.submitted_at), else_=a.due_at), a.id]


def search(
    db: Session, filters: Filters, clock: Clock, *, sort: str, limit: int, offset: int = 0
) -> tuple[Sequence[Row], int]:
    conditions = _conditions(filters, clock)
    total = db.scalar(
        _with_assignee(select(func.count(Application.id))).where(*conditions)
    )
    rows = db.execute(
        _summary_statement(clock)
        .where(*conditions)
        .order_by(*_order(sort, clock))
        .limit(limit)
        .offset(offset)
    ).all()
    return rows, total or 0


def get_summary(db: Session, application_id: int, clock: Clock) -> Row | None:
    return db.execute(
        _summary_statement(clock)
        .where(Application.id == application_id)
        .options(
            selectinload(Application.family_members),
            selectinload(Application.documents),
            selectinload(Application.corrections),
        )
        .execution_options(populate_existing=True)
    ).one_or_none()


def get(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id)


def next_number(db: Session) -> int:
    """Safe only inside a write transaction, which holds the database write lock."""
    return (db.scalar(select(func.max(Application.id))) or 0) + 1


def distinct_places(db: Session) -> tuple[list[str], list[str]]:
    talukas = db.scalars(select(Application.taluka).distinct().order_by(Application.taluka))
    villages = db.scalars(select(Application.village).distinct().order_by(Application.village))
    return list(talukas), list(villages)


def counts(db: Session, user_id: int, clock: Clock) -> Row:
    a, priority = Application, _priority(clock)
    mine = and_(ApplicationAssignment.assigned_to == user_id, a.status.in_(PENDING_STATUSES))

    def count(*conditions: ColumnElement[bool]) -> ColumnElement[int]:
        return func.count(case((and_(*conditions), 1)))

    overdue, due_soon = priority == Priority.OVERDUE.value, priority == Priority.DUE_SOON.value
    return db.execute(
        _with_assignee(
            select(
                func.count(a.id).label("total"),
                count(a.status == Status.RETURNED).label("awaiting_correction"),
                count(a.status == Status.APPROVED).label("approved"),
                count(a.status == Status.REJECTED).label("rejected"),
                count(overdue).label("overdue"),
                count(due_soon).label("due_soon"),
                count(mine).label("my_pending"),
                count(mine, overdue).label("my_overdue"),
                count(mine, due_soon).label("my_due_soon"),
            )
        )
    ).one()


def submitted_between(
    db: Session, start: datetime | None, before: datetime | None
) -> list[Application]:
    statement = select(Application).options(selectinload(Application.events))
    if start:
        statement = statement.where(Application.submitted_at >= start)
    if before:
        statement = statement.where(Application.submitted_at < before)
    return list(db.scalars(statement))
