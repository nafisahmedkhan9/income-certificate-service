from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UTCDateTime, in_check
from app.models.enums import REVIEW_STATUSES, AIProviderName, FeedbackDecision, Language
from app.utils.time import utc_now


class AIReview(Base):
    __tablename__ = "ai_reviews"
    __table_args__ = (
        CheckConstraint(in_check("stage", REVIEW_STATUSES)),
        CheckConstraint(in_check("language", Language)),
        CheckConstraint(in_check("provider", AIProviderName)),
        CheckConstraint("json_valid(response_json)"),
        Index("ix_ai_reviews_application", "application_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    officer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    stage: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(Text)
    fallback_reason: Mapped[str | None] = mapped_column(Text)
    application_version: Mapped[int]
    request_summary: Mapped[str] = mapped_column(Text)
    response_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)


class AIFindingFeedback(Base):
    __tablename__ = "ai_finding_feedback"
    __table_args__ = (
        CheckConstraint(in_check("decision", FeedbackDecision)),
        UniqueConstraint("ai_review_id", "finding_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ai_review_id: Mapped[int] = mapped_column(ForeignKey("ai_reviews.id", ondelete="RESTRICT"))
    finding_id: Mapped[str] = mapped_column(Text)
    officer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    decision: Mapped[str] = mapped_column(Text)
    remarks: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)
