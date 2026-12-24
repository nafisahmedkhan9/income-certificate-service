from pydantic import BaseModel


class OfficeCounts(BaseModel):
    total: int
    awaiting_correction: int
    approved: int
    rejected: int
    overdue: int
    due_soon: int


class MyCounts(BaseModel):
    pending: int
    overdue: int
    due_soon: int


class DashboardSummary(BaseModel):
    office: OfficeCounts
    mine: MyCounts


class Metric(BaseModel):
    """`value` is null when there is nothing to measure yet."""

    value: float | None
    sample_size: int


class StageDurations(BaseModel):
    clerk: Metric
    reviewer: Metric
    officer: Metric
    applicant: Metric


class ReportMetrics(BaseModel):
    average_processing_days: Metric
    median_processing_days: Metric
    decided_within_deadline_percent: Metric
    average_stage_days: StageDurations
    returned_percent: Metric
    complete_at_first_submission_percent: Metric
    currently_overdue: int
    ai_findings_confirmed_percent: Metric
    ai_findings_ignored_percent: Metric
