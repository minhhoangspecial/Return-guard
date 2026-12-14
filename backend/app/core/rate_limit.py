"""In-memory sliding-window rate limiting per client ID and IP address."""
from collections import defaultdict, deque
import time

from fastapi import HTTPException, Request

from app.core.config import get_settings


class SlidingWindowLimiter:
    """Tracks request timestamps per key within a rolling time window."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def record_hit(self, key: str, limit: int, window_seconds: int = 3600) -> None:
        now = time.time()
        timestamps = self._hits[key]
        cutoff = now - window_seconds
        while timestamps and timestamps[0] < cutoff:
            timestamps.popleft()
        if len(timestamps) >= limit:
            raise HTTPException(429, "Too many requests. Please try again in a while.")
        timestamps.append(now)

    def reset(self) -> None:
        self._hits.clear()


rate_limiter = SlidingWindowLimiter()


def extract_client_ip(request: Request, trust_proxy: bool | None = None) -> str:
    """Resolve the caller IP, honoring X-Forwarded-For only when TRUST_PROXY is enabled."""
    use_proxy = get_settings().trust_proxy if trust_proxy is None else trust_proxy
    if use_proxy and request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(
    request: Request,
    client_id: str,
    bucket: str,
    per_client: int,
    per_ip: int,
) -> None:
    """Apply both per-client-ID and per-IP rate limits for an endpoint bucket."""
    rate_limiter.record_hit(f"{bucket}:c:{client_id}", per_client)
    rate_limiter.record_hit(f"{bucket}:ip:{extract_client_ip(request)}", per_ip)
