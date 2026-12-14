"""Daily AI usage quota enforcement."""
from datetime import date

from fastapi import HTTPException

from app.core.config import settings
from app.repositories import usage_repo


def enforce_daily_ai_cap() -> None:
    """Increment today's AI request counter and abort with 503 if the daily cap is exceeded."""
    today_iso = date.today().isoformat()
    count = usage_repo.increment_daily_usage(today_iso)
    if count > settings.daily_ai_cap:
        raise HTTPException(503, "Our daily capacity has been reached. Please try again tomorrow.")
