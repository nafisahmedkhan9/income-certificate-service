from typing import Any

from pydantic import BaseModel


class ErrorOut(BaseModel):
    detail: str
    code: str
    errors: list[dict[str, Any]]


class HealthOut(BaseModel):
    status: str
    database: str


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI documentation for the errors an endpoint can return."""
    return {code: {"model": ErrorOut} for code in status_codes}
