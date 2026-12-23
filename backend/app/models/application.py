from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, in_check
from app.models.enums import (
    CLOSED_STATUSES,
    RESTING_STATUSES,
    ApplicantCategory,
    Purpose,
    Relationship,
)
from app.utils.time import utc_now

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.workflow import ApplicationAssignment, ApplicationCorrection, WorkflowEvent


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint("income_year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'"),
        CheckConstraint("annual_family_income >= 0"),
        CheckConstraint("family_size >= 1"),
        CheckConstraint(in_check("purpose", Purpose)),
        CheckConstraint(in_check("applicant_category", ApplicantCategory)),
        CheckConstraint("applicant_is_minor IN (0,1)"),
        CheckConstraint(in_check("status", RESTING_STATUSES)),
        CheckConstraint(f"({in_check('status', CLOSED_STATUSES)}) = (decided_at IS NOT NULL)"),
        Index("ix_applications_status_due", "status", "due_at"),
        Index("ix_applications_due", "due_at"),
        Index("ix_applications_submitted", "submitted_at"),
        Index("ix_applications_place", "taluka", "village"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reference_number: Mapped[str] = mapped_column(Text, unique=True)
    applicant_name: Mapped[str] = mapped_column(Text)
    applicant_address: Mapped[str] = mapped_column(Text)
    village: Mapped[str] = mapped_column(Text)
    taluka: Mapped[str] = mapped_column(Text)
    district: Mapped[str] = mapped_column(Text)
    income_year: Mapped[str] = mapped_column(Text)
    annual_family_income: Mapped[int]  # whole rupees
    family_size: Mapped[int]
    purpose: Mapped[str] = mapped_column(Text)
    purpose_details: Mapped[str | None] = mapped_column(Text)
    applicant_category: Mapped[str] = mapped_column(Text)
    applicant_is_minor: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    payment_reference: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    submitted_at: Mapped[datetime] = mapped_column(UTCDateTime)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, onupdate=utc_now)

    family_members: Mapped[list[FamilyMember]] = relationship(back_populates="application")
    documents: Mapped[list[Document]] = relationship(back_populates="application")
    assignments: Mapped[list[ApplicationAssignment]] = relationship(back_populates="application")
    corrections: Mapped[list[ApplicationCorrection]] = relationship(back_populates="application")
    events: Mapped[list[WorkflowEvent]] = relationship(
        back_populates="application", order_by="WorkflowEvent.id"
    )


class FamilyMember(Base):
    __tablename__ = "family_members"
    __table_args__ = (
        CheckConstraint(in_check("relationship", Relationship)),
        CheckConstraint("annual_income >= 0"),
        Index("ix_family_members_application", "application_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(Text)
    relationship_: Mapped[str] = mapped_column("relationship", Text)
    occupation: Mapped[str | None] = mapped_column(Text)
    annual_income: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    income_source: Mapped[str | None] = mapped_column(Text)

    application: Mapped[Application] = relationship(back_populates="family_members")
