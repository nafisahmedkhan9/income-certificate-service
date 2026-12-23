from collections.abc import Iterable

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models import ApplicationAssignment, User


def get(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def list_all(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


def by_ids(db: Session, ids: Iterable[int | None]) -> dict[int, User]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return {}
    return {u.id: u for u in db.scalars(select(User).where(User.id.in_(wanted)))}


def any_exist(db: Session) -> bool:
    return bool(db.scalar(select(exists().where(User.id.is_not(None)))))


def least_busy(db: Session, role: str) -> User | None:
    """The active officer in this role with the fewest active assignments."""
    load = (
        select(func.count(ApplicationAssignment.id))
        .where(ApplicationAssignment.assigned_to == User.id, ApplicationAssignment.is_active == 1)
        .correlate(User)
        .scalar_subquery()
    )
    return db.scalar(
        select(User).where(User.role == role, User.is_active == 1).order_by(load, User.id).limit(1)
    )


def last_active_clerk(db: Session, application_id: int) -> User | None:
    """The clerk who most recently handled the application, if still active."""
    return db.scalar(
        select(User)
        .join(ApplicationAssignment, ApplicationAssignment.assigned_to == User.id)
        .where(
            ApplicationAssignment.application_id == application_id,
            User.role == "clerk",
            User.is_active == 1,
        )
        .order_by(ApplicationAssignment.id.desc())
        .limit(1)
    )
