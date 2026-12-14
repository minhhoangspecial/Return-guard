"""Domain exception hierarchy and external provider error formatting."""
import logging

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base domain exception raised by services without coupling to HTTP transport."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    """Input failed a business or domain validation rule."""


class NotFoundError(AppError):
    """Requested resource does not exist or is not visible to the caller."""


class ConflictError(AppError):
    """Operation conflicts with the current resource state or quota."""


class PayloadTooLargeError(AppError):
    """Uploaded payload exceeds the allowed byte limit."""


class UnsupportedMediaError(AppError):
    """Uploaded file type is not supported."""


class ExternalServiceError(AppError):
    """Upstream AI or search provider failed or returned an unusable response."""


class CapacityExceededError(AppError):
    """Daily AI quota or service capacity has been reached."""


def describe_external_error(exc: Exception) -> str:
    """Return a concise, user-safe reason for a failed external call while logging full details."""
    logger.warning("External lookup error (%s): %s", type(exc).__name__, exc)
    code = getattr(exc, "code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    status = getattr(exc, "status", None) or ""
    label = " ".join(part for part in (str(code) if code else "", status) if part)
    message = (getattr(exc, "message", None) or str(exc)).replace("\n", " ")[:220]
    return f"{label}: {message}" if label else message
