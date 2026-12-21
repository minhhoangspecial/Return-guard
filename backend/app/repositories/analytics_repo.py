"""Privacy-safe, cookie-free, ad-blocker-proof server-side pageview & referrer tracking."""
from datetime import date, timedelta
import logging
import re
from urllib.parse import urlparse

from app.db.database import get_connection

logger = logging.getLogger(__name__)

_BOT_UA_RE = re.compile(
    r"bot|crawl|spider|slurp|mediapartners|facebookexternalhit|bytespider|gptbot|perplexity|claudebot|anthropic|lighthouse|headless|uptime|pingdom|curl|wget|python-requests|go-http",
    re.IGNORECASE,
)


def is_bot_user_agent(user_agent: str) -> bool:
    return bool(user_agent and _BOT_UA_RE.search(user_agent))


def extract_external_referrer_host(referer: str, own_host: str = "") -> str:
    """Return only the lowercased hostname of an external Referer header (no query/path stored)."""
    if not referer:
        return ""
    try:
        parsed = urlparse(referer)
    except ValueError:
        return ""
    host = (parsed.hostname or "").strip().lower().lstrip("www.")
    if not host:
        return ""
    own = (own_host or "").strip().lower().split(":")[0].lstrip("www.")
    if own and (host == own or host.endswith("." + own)):
        return ""
    if host in ("doreturn.com", "localhost", "127.0.0.1"):
        return ""
    return host[:120]


def record_page_view(path: str, user_agent: str, referer: str = "", own_host: str = "") -> None:
    """Increment aggregate daily hit counts without storing IPs, cookies, or personal data."""
    try:
        clean_path = (path or "/").split("?")[0][:120]
        day = date.today().isoformat()
        bot_flag = 1 if is_bot_user_agent(user_agent) else 0
        ref_host = "" if bot_flag else extract_external_referrer_host(referer, own_host)
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO page_views (day, path, is_bot, hits) VALUES (?, ?, ?, 1)
                   ON CONFLICT(day, path, is_bot) DO UPDATE SET hits = hits + 1""",
                (day, clean_path, bot_flag),
            )
            if ref_host:
                conn.execute(
                    """INSERT INTO referrers (day, host, hits) VALUES (?, ?, 1)
                       ON CONFLICT(day, host) DO UPDATE SET hits = hits + 1""",
                    (day, ref_host),
                )
    except Exception as exc:
        logger.warning("Failed to record page view for %s: %s", path, exc)


def get_traffic_stats(days: int = 30) -> dict:
    """Return aggregate human views, bot crawls, daily breakdown, top pages, and top referrers."""
    span = max(1, min(365, int(days or 30)))
    since = (date.today() - timedelta(days=span - 1)).isoformat()
    with get_connection() as conn:
        totals = conn.execute(
            """SELECT
                 COALESCE(SUM(CASE WHEN is_bot = 0 THEN hits ELSE 0 END), 0) AS human_views,
                 COALESCE(SUM(CASE WHEN is_bot = 1 THEN hits ELSE 0 END), 0) AS bot_crawls
               FROM page_views WHERE day >= ?""",
            (since,),
        ).fetchone()
        daily_rows = conn.execute(
            """SELECT day,
                 SUM(CASE WHEN is_bot = 0 THEN hits ELSE 0 END) AS human_views,
                 SUM(CASE WHEN is_bot = 1 THEN hits ELSE 0 END) AS bot_crawls
               FROM page_views WHERE day >= ?
               GROUP BY day ORDER BY day DESC""",
            (since,),
        ).fetchall()
        top_pages = conn.execute(
            """SELECT path, SUM(hits) AS hits FROM page_views
               WHERE day >= ? AND is_bot = 0
               GROUP BY path ORDER BY hits DESC LIMIT 20""",
            (since,),
        ).fetchall()
        top_bot_pages = conn.execute(
            """SELECT path, SUM(hits) AS hits FROM page_views
               WHERE day >= ? AND is_bot = 1
               GROUP BY path ORDER BY hits DESC LIMIT 20""",
            (since,),
        ).fetchall()
        top_referrers = conn.execute(
            """SELECT host, SUM(hits) AS hits FROM referrers
               WHERE day >= ?
               GROUP BY host ORDER BY hits DESC LIMIT 20""",
            (since,),
        ).fetchall()

    return {
        "days": span,
        "since": since,
        "total_human_views": int(totals["human_views"] or 0),
        "total_bot_crawls": int(totals["bot_crawls"] or 0),
        "daily": [dict(r) for r in daily_rows],
        "top_pages": [dict(r) for r in top_pages],
        "top_bot_pages": [dict(r) for r in top_bot_pages],
        "top_referrers": [dict(r) for r in top_referrers],
    }
