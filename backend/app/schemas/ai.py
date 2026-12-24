from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, StringConstraints

from app.models.enums import (
    AIProviderName,
    FallbackReason,
    FeedbackDecision,
    FindingType,
    Language,
    Severity,
    Status,
)
from app.schemas.applications import OfficerOut, normalize


class Finding(BaseModel):
    id: str  # r1, r2 for rule-based checks; a1, a2 for the AI model
    source: Literal["rules", "ai"]
    type: FindingType
    severity: Severity
    message: str
    evidence_reference: str | None
    recommendation: str


class ReviewContent(BaseModel):
    """What is stored for a review. It has no field for a decision, on purpose."""

    summary: str
    findings: list[Finding]
    suggested_next_step: str
    draft_remarks: str
    limitations: list[str]
    disclaimer: str


class AssistRequest(BaseModel):
    language: Language


class FeedbackRequest(BaseModel):
    decision: FeedbackDecision
    remarks: Annotated[str, BeforeValidator(normalize), StringConstraints(max_length=2000)] | None = (
        None
    )


class FeedbackOut(BaseModel):
    decision: FeedbackDecision
    remarks: str | None
    created_at: datetime


class FindingOut(Finding):
    feedback: FeedbackOut | None = None


class AIReviewOut(ReviewContent):
    id: int
    application_id: int
    officer: OfficerOut
    stage: Status
    language: Language
    provider: AIProviderName
    model: str | None
    fallback_reason: FallbackReason | None
    outdated: bool  # the application changed after this review
    created_at: datetime
    findings: list[FindingOut]
