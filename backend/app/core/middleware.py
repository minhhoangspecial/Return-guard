"""HTTP middleware for response security headers."""
from fastapi import Request

CSP_HEADER_VALUE = (
    "default-src 'self'; "
    "script-src 'self' https://static.cloudflareinsights.com; "
    "connect-src 'self' https://cloudflareinsights.com; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "frame-ancestors 'none'"
)


async def add_security_headers(request: Request, call_next):
    """Attach baseline security headers and mark API routes as non-indexable."""
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["X-Robots-Tag"] = "noindex"
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": CSP_HEADER_VALUE,
        }
    )
    return response
