from collections.abc import Iterable, Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AIFindingFeedback, AIReview, Application


def for_application(db: Session, application_id: int) -> Sequence[AIReview]:
    """Newest first."""
    return db.scalars(
        select(AIReview).where(AIReview.application_id == application_id).order_by(AIReview.id.desc())
    ).all()


def get(db: Session, review_id: int) -> AIReview | None:
    return db.get(AIReview, review_id)


def latest(
    db: Session, application_id: int, *, stage: str, language: str, version: int
) -> AIReview | None:
    return db.scalar(
        select(AIReview)
        .where(
            AIReview.application_id == application_id,
            AIReview.stage == stage,
            AIReview.language == language,
            AIReview.application_version == version,
        )
        .order_by(AIReview.id.desc())
        .limit(1)
    )


def feedback(db: Session, review_ids: Iterable[int]) -> Sequence[AIFindingFeedback]:
    return db.scalars(
        select(AIFindingFeedback).where(AIFindingFeedback.ai_review_id.in_(list(review_ids)))
    ).all()


def feedback_for(db: Session, review_id: int, finding_id: str) -> AIFindingFeedback | None:
    return db.scalar(
        select(AIFindingFeedback).where(
            AIFindingFeedback.ai_review_id == review_id, AIFindingFeedback.finding_id == finding_id
        )
    )


def model_feedback_decisions(
    db: Session, start: datetime | None, before: datetime | None
) -> list[str]:
    """Officers' decisions on findings from the AI model, not on the rule-based checks."""
    statement = (
        select(AIFindingFeedback.decision)
        .join(AIReview, AIReview.id == AIFindingFeedback.ai_review_id)
        .join(Application, Application.id == AIReview.application_id)
        .where(AIFindingFeedback.finding_id.like("a%"))
    )
    if start:
        statement = statement.where(Application.submitted_at >= start)
    if before:
        statement = statement.where(Application.submitted_at < before)
    return list(db.scalars(statement))
