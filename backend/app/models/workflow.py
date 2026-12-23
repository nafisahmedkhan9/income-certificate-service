from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, in_check
from app.models.enums import REVIEW_STATUSES, EventCategory, Status
from app.utils.time import utc_now

if TYPE_CHECKING:
    from app.models.application import Application


class ApplicationAssignment(Base):
    __tablename__ = "application_assignments"
    __table_args__ = (
        CheckConstraint("is_active IN (0,1)"),
        CheckConstraint("(is_active = 1) = (ended_at IS NULL)"),
        Index(
            "ux_assignments_one_active",
            "application_id",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
        Index("ix_assignments_officer", "assigned_to", "is_active"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    assigned_to: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    assigned_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    assigned_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    is_active: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))

    application: Mapped[Application] = relationship(back_populates="assignments")


class ApplicationCorrection(Base):
    __tablename__ = "application_corrections"
    __table_args__ = (
        CheckConstraint(in_check("returned_from", REVIEW_STATUSES)),
        CheckConstraint("length(trim(correction_reason)) > 0"),
        CheckConstraint("(resubmitted_at IS NULL) = (resubmitted_by IS NULL)"),
        CheckConstraint(
            "resubmitted_at IS NULL OR length(trim(coalesce(resubmission_remarks,''))) > 0"
        ),
        Index("ix_corrections_application", "application_id"),
        Index(
            "ux_corrections_one_open",
            "application_id",
            unique=True,
            sqlite_where=text("resubmitted_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    returned_from: Mapped[str] = mapped_column(Text)
    correction_reason: Mapped[str] = mapped_column(Text)
    resubmitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    resubmitted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    resubmission_remarks: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    application: Mapped[Application] = relationship(back_populates="corrections")


class WorkflowEvent(Base):
    """Audit history. Database triggers reject UPDATE and DELETE."""

    __tablename__ = "workflow_events"
    __table_args__ = (
        CheckConstraint(in_check("category", EventCategory)),
        CheckConstraint(in_check("from_status", Status)),
        CheckConstraint(in_check("to_status", Status)),
        CheckConstraint("details_json IS NULL OR json_valid(details_json)"),
        Index("ix_events_application", "application_id", "id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    category: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    actor_name: Mapped[str] = mapped_column(Text)
    actor_role: Mapped[str] = mapped_column(Text)
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str] = mapped_column(Text)
    remarks: Mapped[str | None] = mapped_column(Text)
    correction_id: Mapped[int | None] = mapped_column(
        ForeignKey("application_corrections.id", ondelete="RESTRICT")
    )
    details_json: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    application: Mapped[Application] = relationship(back_populates="events")
