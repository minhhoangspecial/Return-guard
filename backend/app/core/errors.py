"""Domain exception hierarchy and external provider error formatting."""
import logging
import re

logger = logging.getLogger(__name__)

_SENSITIVE_PROVIDER_PATTERN = re.compile(
    r"(gemini|googleapis|generativelanguage|google|tavily|openai|anthropic|models/|api[_-]?key|quota|resource_exhausted)",
    re.IGNORECASE,
)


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
    """Return a concise, provider-agnostic reason for a failed external call while logging full details."""
    logger.warning("External lookup error (%s): %s", type(exc).__name__, exc)
    code = getattr(exc, "code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    if code == 429:
        return "The service is temporarily busy. Please try again in a moment."
    if code in (401, 403, 500, 502, 503, 504):
        return "The lookup service is temporarily unavailable. Please try again shortly."

    message = (getattr(exc, "message", None) or str(exc)).replace("\n", " ")[:220]
    if _SENSITIVE_PROVIDER_PATTERN.search(message):
        return "The lookup service is temporarily unavailable. Please try again shortly."
    return message or "The lookup service is temporarily unavailable. Please try again shortly."
