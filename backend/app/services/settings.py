import json
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models import SystemSetting
from app.repositories import settings as settings_repo
from app.schemas.settings import SystemSettings
from app.utils.errors import validation_error


def load(db: Session) -> SystemSettings:
    return SystemSettings.model_validate(_stored_values(db))


def ensure_defaults(db: Session) -> None:
    """Add any missing setting. Existing values are left alone. The caller commits."""
    stored = _stored_values(db)
    for key, value in SystemSettings().model_dump(mode="json").items():
        if key not in stored:
            db.add(SystemSetting(setting_key=key, setting_value=_encode(value)))


def update(db: Session, changes: dict[str, Any], updated_by: int) -> SystemSettings:
    rows = {row.setting_key: row for row in settings_repo.list_all(db)}
    try:
        updated = SystemSettings.model_validate(_stored_values(db) | changes)
    except ValidationError as exc:
        raise validation_error(exc.errors(include_context=False)) from exc
    values = updated.model_dump(mode="json")
    for key in changes:
        encoded = _encode(values[key])
        row = rows.get(key)
        if row is None:
            db.add(SystemSetting(setting_key=key, setting_value=encoded, updated_by=updated_by))
        elif row.setting_value != encoded:
            row.setting_value = encoded
            row.updated_by = updated_by
    db.commit()
    return updated


def _stored_values(db: Session) -> dict[str, Any]:
    return {row.setting_key: json.loads(row.setting_value) for row in settings_repo.list_all(db)}


def _encode(value: Any) -> str:
    # Sets are serialized in arbitrary order; sort them so equal values compare equal.
    if isinstance(value, list) and all(isinstance(v, (int, str)) for v in value):
        value = sorted(value)
    return json.dumps(value, ensure_ascii=False)
