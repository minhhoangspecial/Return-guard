"""Translation from domain exceptions to HTTP JSON responses."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.errors import (
    AppError,
    CapacityExceededError,
    ConflictError,
    ExternalServiceError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaError,
    ValidationError,
)

ERROR_STATUS_MAP: dict[type[AppError], int] = {
    ValidationError: 422,
    NotFoundError: 404,
    ConflictError: 409,
    PayloadTooLargeError: 413,
    UnsupportedMediaError: 415,
    ExternalServiceError: 502,
    CapacityExceededError: 503,
}


def status_code_for_error(exc: AppError) -> int:
    """Resolve the HTTP status code for a domain exception."""
    for exc_type, status_code in ERROR_STATUS_MAP.items():
        if isinstance(exc, exc_type):
            return status_code
    return 500


def register_error_handlers(app: FastAPI) -> None:
    """Attach FastAPI exception handlers that map domain AppError instances to HTTP responses."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=status_code_for_error(exc), content={"detail": exc.message})
