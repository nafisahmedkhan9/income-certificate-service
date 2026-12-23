from datetime import timedelta

import jwt

from app.config import Settings
from app.utils.time import utc_now

ALGORITHM = "HS256"


def create_token(user_id: int, settings: Settings) -> str:
    now = utc_now()
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)


def read_user_id(token: str, settings: Settings) -> int | None:
    """Return the user id, or None if the token is invalid or expired."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
