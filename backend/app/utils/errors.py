"""Consistent API errors: {"detail", "code", "errors"}. The frontend translates by code."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        errors: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.errors = errors or []
        self.headers = headers


def not_authenticated() -> AppError:
    return AppError(401, "NOT_AUTHENTICATED", "Please log in to continue.")


def error_response(error: AppError) -> JSONResponse:
    return JSONResponse(
        {"detail": error.detail, "code": error.code, "errors": error.errors},
        status_code=error.status_code,
        headers=error.headers,
    )


def validation_error(errors: list[dict[str, Any]]) -> AppError:
    """Build a 422 from Pydantic errors. Input values are left out: they may be passwords."""
    items = [
        {
            "field": ".".join(str(part) for part in e["loc"] if part != "body"),
            "type": e["type"],
            "message": e["msg"],
        }
        for e in errors
    ]
    return AppError(422, "VALIDATION_ERROR", "Some of the submitted information is not valid.", items)


_HTTP_CODES = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "FILE_TOO_LARGE"}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc)

    @app.exception_handler(RequestValidationError)
    def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(validation_error(list(exc.errors())))

    @app.exception_handler(HTTPException)
    def handle_http(_: Request, exc: HTTPException) -> JSONResponse:
        code = _HTTP_CODES.get(exc.status_code, "HTTP_ERROR")
        return error_response(
            AppError(exc.status_code, code, str(exc.detail), headers=dict(exc.headers or {}))
        )

    @app.exception_handler(Exception)
    def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return error_response(AppError(500, "INTERNAL_ERROR", "Something went wrong. Please try again."))
