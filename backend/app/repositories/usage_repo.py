"""Persistence queries for daily AI usage counters."""
from app.db.database import get_connection


def increment_daily_usage(day_iso: str) -> int:
    """Atomically increment and return today's AI call count."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO usage(day, n) VALUES(?, 1) ON CONFLICT(day) DO UPDATE SET n = n + 1",
            (day_iso,),
        )
        row = conn.execute("SELECT n FROM usage WHERE day=?", (day_iso,)).fetchone()
        return int(row[0])
