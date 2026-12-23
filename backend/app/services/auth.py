from sqlalchemy.orm import Session

from app.config import Settings
from app.models import User
from app.repositories import users
from app.security.passwords import verify_password
from app.security.throttle import LoginThrottle
from app.security.tokens import read_user_id
from app.utils.errors import AppError, not_authenticated


def login(
    db: Session, throttle: LoginThrottle, *, email: str, password: str, client: str
) -> User:
    key = f"{client}|{email}"
    if wait := throttle.retry_after(key):
        raise AppError(
            429,
            "TOO_MANY_ATTEMPTS",
            "Too many failed attempts. Please try again later.",
            headers={"Retry-After": str(wait)},
        )
    user = users.get_by_email(db, email)
    password_ok = verify_password(password, user.password_hash if user else None)
    if user is None or not password_ok or not user.is_active:
        throttle.record_failure(key)
        # One message for every cause, so the response does not reveal which accounts exist.
        raise AppError(401, "INVALID_CREDENTIALS", "The email or password is incorrect.")
    throttle.reset(key)
    return user


def user_from_token(db: Session, token: str | None, settings: Settings) -> User:
    """Reads the user each time, so deactivating an account takes effect immediately."""
    user_id = read_user_id(token, settings) if token else None
    user = users.get(db, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise not_authenticated()
    return user
