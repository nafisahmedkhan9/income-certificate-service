"""Measurements from recorded history. No estimates: empty samples are reported as empty."""

import json
from collections import defaultdict
from datetime import datetime
from statistics import mean, median

from sqlalchemy.orm import Session

from app.models.enums import CLOSED_STATUSES, EventAction, EventCategory, FeedbackDecision, Status
from app.repositories import ai_reviews
from app.repositories import applications as repo
from app.schemas.applications import STAGE_OF, Stage
from app.schemas.dashboard import Metric, ReportMetrics, StageDurations
from app.utils.time import utc_now

DAY = 86400


def _average(values: list[float]) -> Metric:
    return Metric(value=round(mean(values), 1) if values else None, sample_size=len(values))


def _percent(flags: list[bool]) -> Metric:
    value = round(100 * sum(flags) / len(flags), 1) if flags else None
    return Metric(value=value, sample_size=len(flags))


def metrics(db: Session, start: datetime | None, before: datetime | None) -> ReportMetrics:
    applications = repo.submitted_between(db, start, before)
    now = utc_now()
    processing: list[float] = []
    in_time: list[bool] = []
    returned: list[bool] = []
    complete: list[bool] = []
    stage_days: dict[Stage, list[float]] = defaultdict(list)

    for app in applications:
        steps = [e for e in app.events if e.category == EventCategory.WORKFLOW]
        if app.decided_at:
            processing.append((app.decided_at - app.submitted_at).total_seconds() / DAY)
            in_time.append(app.decided_at <= app.due_at)
        returned.append(any(e.action == EventAction.RETURN for e in steps))
        first = json.loads(steps[0].details_json or "{}")
        complete.append(not first.get("missing_categories"))

        # Total time per stage visited, counting only time that has ended.
        spent: dict[Stage, float] = defaultdict(float)
        for current, following in zip(steps, steps[1:]):
            if current.to_status != Status.RESUBMITTED:
                stage = STAGE_OF[Status(current.to_status)]
                spent[stage] += (following.created_at - current.created_at).total_seconds() / DAY
        for stage, days in spent.items():
            stage_days[stage].append(days)

    decisions = ai_reviews.model_feedback_decisions(db, start, before)
    return ReportMetrics(
        average_processing_days=_average(processing),
        median_processing_days=Metric(
            value=round(median(processing), 1) if processing else None, sample_size=len(processing)
        ),
        decided_within_deadline_percent=_percent(in_time),
        average_stage_days=StageDurations(
            **{
                s.value: _average(stage_days[s])
                for s in (Stage.CLERK, Stage.REVIEWER, Stage.OFFICER, Stage.APPLICANT)
            }
        ),
        returned_percent=_percent(returned),
        complete_at_first_submission_percent=_percent(complete),
        currently_overdue=sum(
            a.status not in CLOSED_STATUSES and a.due_at < now for a in applications
        ),
        # Precision: ignored findings say nothing about whether the AI was right.
        ai_findings_confirmed_percent=_percent(
            [d == FeedbackDecision.ACCEPTED for d in decisions if d != FeedbackDecision.IGNORED]
        ),
        ai_findings_ignored_percent=_percent([d == FeedbackDecision.IGNORED for d in decisions]),
    )
