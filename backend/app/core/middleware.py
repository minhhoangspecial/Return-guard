"""HTTP middleware for response security headers and privacy-safe server-side analytics."""
from fastapi import Request

from app.repositories import analytics_repo

CSP_HEADER_VALUE = (
    "default-src 'self'; "
    "script-src 'self' https://static.cloudflareinsights.com; "
    "connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "frame-ancestors 'none'"
)


async def add_security_headers(request: Request, call_next):
    """Attach baseline security headers, mark API non-indexable, and count HTML pageviews."""
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/api/"):
        response.headers["X-Robots-Tag"] = "noindex"
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": CSP_HEADER_VALUE,
        }
    )

    content_type = response.headers.get("content-type", "")
    if (
        request.method == "GET"
        and response.status_code == 200
        and "text/html" in content_type
        and not path.startswith("/api/")
        and not path.startswith("/assets/")
    ):
        analytics_repo.record_page_view(
            path=path,
            user_agent=request.headers.get("user-agent", ""),
            referer=request.headers.get("referer", ""),
            own_host=request.headers.get("host", ""),
        )
    return response
