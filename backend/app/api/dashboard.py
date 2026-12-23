from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, ReadDb
from app.schemas.applications import ApplicationSummary
from app.schemas.common import error_responses
from app.schemas.dashboard import DashboardSummary, ReportMetrics
from app.services import applications, reports

router = APIRouter(responses=error_responses(401))


@router.get(
    "/dashboard/summary", response_model=DashboardSummary, tags=["Dashboard"], summary="Counts"
)
def summary(user: CurrentUser, db: ReadDb) -> DashboardSummary:
    """`office` covers every application; `mine` covers the current officer's pending work."""
    return applications.dashboard_summary(db, user)


@router.get(
    "/dashboard/priority-applications",
    response_model=list[ApplicationSummary],
    tags=["Dashboard"],
    summary="My work in priority order",
)
def priority_applications(
    user: CurrentUser, db: ReadDb, limit: Annotated[int, Query(ge=1, le=50)] = 10
) -> list[ApplicationSummary]:
    return applications.priority_queue(db, user, limit)


@router.get(
    "/reports/metrics", response_model=ReportMetrics, tags=["Reports"], summary="Process metrics"
)
def metrics(
    _: CurrentUser,
    db: ReadDb,
    from_: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
) -> ReportMetrics:
    """Based on applications submitted between the two dates, inclusive."""
    return reports.metrics(
        db,
        applications.day_start(from_) if from_ else None,
        applications.day_start(to + timedelta(days=1)) if to else None,
    )
