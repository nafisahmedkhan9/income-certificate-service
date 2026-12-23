"""Startup and demo reset."""

import logging

from sqlalchemy import select

from app.config import Settings
from app.database import Database
from app.models import Document
from app.repositories import users
from app.services import seed
from app.services import settings as settings_service

logger = logging.getLogger(__name__)


def initialize(database: Database, settings: Settings) -> None:
    """Migrate, add missing settings and, if the database has no users, add demo data."""
    database.upgrade()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    with database.write_session() as db:
        settings_service.ensure_defaults(db)
        db.flush()
        if settings.seed_demo_data and not users.any_exist(db):
            seed.seed_demo_data(db, settings.uploads_dir)
            logger.info("Demo data created")
        db.commit()


def reset_demo(database: Database, settings: Settings) -> None:
    """Delete everything, including audit history, and rebuild the demo data."""
    database.upgrade()
    with database.read_session() as db:
        stored = list(db.scalars(select(Document.stored_name).where(Document.stored_name.is_not(None))))
    database.drop_all()
    for name in stored:
        (settings.uploads_dir / name).unlink(missing_ok=True)
    initialize(database, settings)
