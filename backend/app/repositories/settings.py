from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SystemSetting


def list_all(db: Session) -> list[SystemSetting]:
    return list(db.scalars(select(SystemSetting).order_by(SystemSetting.setting_key)))
