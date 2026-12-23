from datetime import datetime

from sqlalchemy import CheckConstraint, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UTCDateTime, in_check
from app.models.enums import Role
from app.utils.time import utc_now


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(in_check("role", Role)),
        CheckConstraint("is_active IN (0,1)"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    name_mr: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text(collation="NOCASE"), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    is_active: Mapped[int] = mapped_column(Integer, default=1, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now)
