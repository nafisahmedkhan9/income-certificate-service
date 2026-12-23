from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UTCDateTime, in_check
from app.models.enums import DocumentCategory, VerificationStatus
from app.utils.time import utc_now

if TYPE_CHECKING:
    from app.models.application import Application


class Document(Base):
    """A checklist entry. Without a file it is an empty slot for a required category."""

    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint(in_check("category", DocumentCategory)),
        CheckConstraint("is_current IN (0,1)"),
        CheckConstraint(in_check("verification_status", VerificationStatus)),
        CheckConstraint("(stored_name IS NULL) = (file_name IS NULL)"),
        CheckConstraint(
            "stored_name IS NULL OR (document_type IS NOT NULL AND uploaded_at IS NOT NULL)"
        ),
        CheckConstraint("verification_status <> 'verified' OR stored_name IS NOT NULL"),
        CheckConstraint(
            "verification_status = 'pending' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)"
        ),
        CheckConstraint(
            "verification_status NOT IN ('invalid','requires_clarification','not_applicable')"
            " OR length(trim(coalesce(remarks,''))) > 0"
        ),
        Index("ix_documents_application", "application_id", "is_current"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    category: Mapped[str] = mapped_column(Text)
    document_type: Mapped[str | None] = mapped_column(Text)
    file_name: Mapped[str | None] = mapped_column(Text)
    stored_name: Mapped[str | None] = mapped_column(Text, unique=True)
    mime_type: Mapped[str | None] = mapped_column(Text)
    size_bytes: Mapped[int | None]
    is_current: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    verification_status: Mapped[str] = mapped_column(
        Text, default=VerificationStatus.PENDING.value, server_default=text("'pending'")
    )
    remarks: Mapped[str | None] = mapped_column(Text)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    uploaded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    verified_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    verified_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)

    application: Mapped[Application] = relationship(back_populates="documents")
