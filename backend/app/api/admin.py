from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import ReadDb, WriteDb, require
from app.models import User
from app.repositories import users
from app.schemas.auth import UserOut
from app.schemas.common import error_responses
from app.schemas.settings import SettingsUpdate, SystemSettings
from app.security.permissions import Capability
from app.services import settings as settings_service

router = APIRouter(
    prefix="/admin", tags=["Administration"], responses=error_responses(401, 403)
)
Administrator = Annotated[User, Depends(require(Capability.ADMINISTER))]


@router.get("/users", response_model=list[UserOut], summary="List officers")
def list_users(_: Administrator, db: ReadDb) -> list[User]:
    return users.list_all(db)


@router.get("/settings", response_model=SystemSettings, summary="Read system settings")
def read_settings(_: Administrator, db: ReadDb) -> SystemSettings:
    return settings_service.load(db)


@router.put(
    "/settings",
    response_model=SystemSettings,
    summary="Change system settings",
    responses=error_responses(422),
)
def update_settings(body: SettingsUpdate, user: Administrator, db: WriteDb) -> SystemSettings:
    """Change only the keys provided. Deadlines already stored on applications do not move."""
    return settings_service.update(db, body.settings, updated_by=user.id)
