from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Path, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import Database
from app.models import User
from app.security.permissions import Capability
from app.services import access, auth

SESSION_COOKIE = "sevasetu_session"

# The largest integer SQLite can store; anything beyond it cannot be looked up.
RecordId = Annotated[int, Path(ge=1, le=2**63 - 1)]


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_read_db(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.database
    with database.read_session() as session:
        yield session


def get_write_db(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.database
    with database.write_session() as session:
        yield session


AppSettings = Annotated[Settings, Depends(get_app_settings)]
ReadDb = Annotated[Session, Depends(get_read_db)]
WriteDb = Annotated[Session, Depends(get_write_db)]


def get_current_user(request: Request, db: ReadDb, settings: AppSettings) -> User:
    return auth.user_from_token(db, request.cookies.get(SESSION_COOKIE), settings)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require(capability: Capability) -> Callable[[User], User]:
    """Dependency: a logged-in user whose role has the capability."""

    def dependency(user: CurrentUser) -> User:
        access.ensure_capability(user, capability)
        return user

    return dependency
