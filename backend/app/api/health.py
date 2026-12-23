import logging

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import ReadDb
from app.schemas.common import HealthOut, error_responses
from app.utils.errors import AppError

router = APIRouter(tags=["Health"])
logger = logging.getLogger(__name__)


@router.get(
    "/health",
    response_model=HealthOut,
    summary="Service and database status",
    responses=error_responses(503),
)
def health(db: ReadDb) -> HealthOut:
    try:
        db.execute(text("SELECT 1 FROM users LIMIT 1"))
    except SQLAlchemyError as exc:
        logger.error("Health check failed", exc_info=exc)
        raise AppError(503, "DATABASE_UNAVAILABLE", "The database is not available.") from exc
    return HealthOut(status="ok", database="ok")
