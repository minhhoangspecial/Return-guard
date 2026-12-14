"""Request authentication helpers (anonymous client ID and admin token)."""
import re
import secrets

from fastapi import Header, HTTPException

from app.core.config import get_settings

CLIENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{20,64}$")


def require_client_id(x_client_id: str | None = Header(None)) -> str:
    """Validate the anonymous per-browser ID used to isolate visitor data."""
    if not x_client_id or not CLIENT_ID_PATTERN.match(x_client_id):
        raise HTTPException(401, "Missing or invalid client ID. Please reload the page.")
    return x_client_id


def require_admin_token(x_admin_token: str | None = Header(None)) -> None:
    """Verify the admin header in constant time; return 404 to avoid exposing the endpoint."""
    expected = get_settings().admin_token
    if not expected or not x_admin_token or not secrets.compare_digest(x_admin_token, expected):
        raise HTTPException(404, "Not found")
