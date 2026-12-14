"""Formatting helpers for external provider errors."""


def describe_external_error(exc: Exception) -> str:
    """Return a concise, user-safe reason for a failed external call while logging full details."""
    print(f"[lookup error] {type(exc).__name__}: {exc}")
    code = getattr(exc, "code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    status = getattr(exc, "status", None) or ""
    label = " ".join(part for part in (str(code) if code else "", status) if part)
    message = (getattr(exc, "message", None) or str(exc)).replace("\n", " ")[:220]
    return f"{label}: {message}" if label else message
