from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import CurrentUser, ReadDb, RecordId, WriteDb
from app.models.enums import EventCategory, Status
from app.repositories import applications as repo
from app.repositories.applications import Filters
from app.schemas.applications import (
    STAGE_STATUSES,
    ApplicationCreate,
    ApplicationDetail,
    ApplicationPage,
    ApplicationUpdate,
    DecisionRequest,
    EventOut,
    FilterOptions,
    Priority,
    ReasonRequest,
    ResubmitRequest,
    SortKey,
    Stage,
    VersionedRequest,
    normalize,
)
from app.schemas.common import error_responses
from app.services import applications as service
from app.services import workflow

router = APIRouter(prefix="/applications", responses=error_responses(401))
DATA, FLOW = ["Applications"], ["Workflow"]


def _filters(
    user: CurrentUser,
    q: Annotated[
        str | None, Query(max_length=100, description="Applicant name or reference number")
    ] = None,
    status: Annotated[list[Status] | None, Query()] = None,
    stage: Stage | None = None,
    taluka: str | None = None,
    village: str | None = None,
    priority: Priority | None = None,
    submitted_from: date | None = None,
    submitted_to: date | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
    scope: Annotated[
        Literal["all", "mine"], Query(description="mine: assigned to the current officer")
    ] = "all",
) -> Filters:
    statuses = list(status or [])
    if stage:
        in_stage = STAGE_STATUSES[stage]
        statuses = [s for s in in_stage if not statuses or s in statuses] or [Status.RESUBMITTED]

    def day_after(day: date | None):
        return service.day_start(day + timedelta(days=1)) if day else None

    return Filters(
        q=normalize(q) or None,
        statuses=statuses,
        taluka=normalize(taluka),
        village=normalize(village),
        priority=priority,
        submitted_from=service.day_start(submitted_from) if submitted_from else None,
        submitted_before=day_after(submitted_to),
        due_from=service.day_start(due_from) if due_from else None,
        due_before=day_after(due_to),
        assigned_to=user.id if scope == "mine" else None,
    )


@router.get("", response_model=ApplicationPage, tags=DATA, summary="Search applications")
def list_applications(
    db: ReadDb,
    filters: Annotated[Filters, Depends(_filters)],
    sort: SortKey = "priority",
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ApplicationPage:
    """All officers can read every application. Dates are Indian calendar days, inclusive."""
    return service.search(db, filters, sort=sort, page=page, page_size=page_size)


@router.get(
    "/filter-options", response_model=FilterOptions, tags=DATA, summary="Values for list filters"
)
def filter_options(_: CurrentUser, db: ReadDb) -> FilterOptions:
    talukas, villages = repo.distinct_places(db)
    return FilterOptions(talukas=talukas, villages=villages)


@router.post(
    "",
    response_model=ApplicationDetail,
    status_code=201,
    tags=DATA,
    summary="Register a received application",
    responses=error_responses(403, 422),
)
def register(body: ApplicationCreate, user: CurrentUser, db: WriteDb) -> ApplicationDetail:
    return service.get_detail(db, user, service.register(db, user, body))


@router.get(
    "/{application_id}",
    response_model=ApplicationDetail,
    tags=DATA,
    summary="Application details",
    responses=error_responses(404),
)
def detail(application_id: RecordId, user: CurrentUser, db: ReadDb) -> ApplicationDetail:
    """`allowed_actions` lists what the current officer can do now."""
    return service.get_detail(db, user, application_id)


@router.put(
    "/{application_id}",
    response_model=ApplicationDetail,
    tags=DATA,
    summary="Correct application data",
    responses=error_responses(403, 404, 409, 422),
)
def update(
    application_id: RecordId, body: ApplicationUpdate, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    """Old and new values are kept in the history."""
    service.update(db, user, application_id, body)
    return service.get_detail(db, user, application_id)


@router.get(
    "/{application_id}/history",
    response_model=list[EventOut],
    tags=DATA,
    summary="Audit history, oldest first",
    responses=error_responses(404),
)
def history(
    application_id: RecordId, _: CurrentUser, db: ReadDb, category: EventCategory | None = None
) -> list[EventOut]:
    return service.get_history(db, application_id, category)


FLOW_ERRORS = error_responses(403, 404, 409, 422)


@router.post(
    "/{application_id}/start-review",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Clerk starts verification",
    responses=FLOW_ERRORS,
)
def start_review(
    application_id: RecordId, body: VersionedRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    workflow.start_review(db, user, application_id, body.version)
    return service.get_detail(db, user, application_id)


@router.post(
    "/{application_id}/forward",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Forward to the next officer",
    responses=FLOW_ERRORS,
)
def forward(
    application_id: RecordId, body: DecisionRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    """Responds with UNRESOLVED_ITEMS until unverified categories are acknowledged."""
    workflow.forward(db, user, application_id, body)
    return service.get_detail(db, user, application_id)


@router.post(
    "/{application_id}/return",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Return for correction",
    responses=FLOW_ERRORS,
)
def return_for_correction(
    application_id: RecordId, body: ReasonRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    workflow.return_for_correction(db, user, application_id, body)
    return service.get_detail(db, user, application_id)


@router.post(
    "/{application_id}/resubmit",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Clerk records the applicant's corrections",
    responses=FLOW_ERRORS,
)
def resubmit(
    application_id: RecordId, body: ResubmitRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    """Verification restarts at the clerk stage and all documents become pending."""
    workflow.resubmit(db, user, application_id, body)
    return service.get_detail(db, user, application_id)


@router.post(
    "/{application_id}/approve",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Final officer approves",
    responses=FLOW_ERRORS,
)
def approve(
    application_id: RecordId, body: DecisionRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    """Marks the workflow approved. No certificate is issued."""
    workflow.approve(db, user, application_id, body)
    return service.get_detail(db, user, application_id)


@router.post(
    "/{application_id}/reject",
    response_model=ApplicationDetail,
    tags=FLOW,
    summary="Final officer rejects",
    responses=FLOW_ERRORS,
)
def reject(
    application_id: RecordId, body: ReasonRequest, user: CurrentUser, db: WriteDb
) -> ApplicationDetail:
    workflow.reject(db, user, application_id, body)
    return service.get_detail(db, user, application_id)
