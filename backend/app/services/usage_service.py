"""Daily AI usage quota enforcement."""
from datetime import date

from app.core.config import get_settings
from app.core.errors import CapacityExceededError
from app.repositories import usage_repo


def enforce_daily_ai_cap() -> None:
    """Increment today's AI request counter and raise if the daily cap is exceeded."""
    today_iso = date.today().isoformat()
    count = usage_repo.increment_daily_usage(today_iso)
    if count > get_settings().daily_ai_cap:
        raise CapacityExceededError("Our daily capacity has been reached. Please try again tomorrow.")
