"""Server-side SEO metadata injection, robots.txt, and sitemap.xml rendering."""
import html as htmllib
import json
import re

from app.core.config import get_settings
from app.core.errors import NotFoundError

SEO_PAGES: dict[str, tuple[str, str]] = {
    "/": (
        "ReturnGuard – Return Deadline Tracker for Your Receipts",
        "Snap a receipt and see how long you have to return an item. ReturnGuard reads the date and store, "
        "checks the store's return policy and reminds you in time.",
    ),
    "/disclaimer": (
        "Disclaimer – ReturnGuard",
        "ReturnGuard gives estimated return deadlines only. Read what the estimates can and cannot tell you.",
    ),
    "/terms": (
        "Terms of Use – ReturnGuard",
        "The terms for using ReturnGuard.",
    ),
    "/privacy": (
        "Privacy Policy – ReturnGuard",
        "What ReturnGuard collects from your receipts, who processes it and how to delete it.",
    ),
}


def build_json_ld_webapp(site_url: str, description: str) -> str:
    """Build Schema.org WebApplication JSON-LD script tag for the home page."""
    payload = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": "ReturnGuard",
        "url": site_url,
        "description": description,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Any (web browser)",
    }
    escaped_json = json.dumps(payload).replace("</", "<\\/")
    return f'<script type="application/ld+json">{escaped_json}</script>'


def build_seo_head(path: str, site_url: str | None = None) -> str:
    """Generate per-route title, meta, OpenGraph, Twitter, canonical, and JSON-LD tags."""
    title, description = SEO_PAGES[path]
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    escape = htmllib.escape

    tags = [
        f"<title>{escape(title)}</title>",
        f'<meta name="description" content="{escape(description)}" />',
        '<meta name="robots" content="index,follow,max-image-preview:large" />',
        '<meta property="og:type" content="website" />',
        '<meta property="og:site_name" content="ReturnGuard" />',
        f'<meta property="og:title" content="{escape(title)}" />',
        f'<meta property="og:description" content="{escape(description)}" />',
        '<meta name="twitter:card" content="summary_large_image" />',
        f'<meta name="twitter:title" content="{escape(title)}" />',
        f'<meta name="twitter:description" content="{escape(description)}" />',
    ]
    if resolved_site_url:
        page_url = resolved_site_url + ("" if path == "/" else path)
        og_image = f"{escape(resolved_site_url)}/og-image.png"
        tags.extend(
            [
                f'<link rel="canonical" href="{escape(page_url)}" />',
                f'<meta property="og:url" content="{escape(page_url)}" />',
                f'<meta property="og:image" content="{og_image}" />',
                f'<meta name="twitter:image" content="{og_image}" />',
            ]
        )
        if path == "/":
            tags.append(build_json_ld_webapp(resolved_site_url, description))
    return "\n    ".join(tags)


def render_seo_html(path: str) -> str:
    """Inject route-specific SEO head tags into the built frontend index.html."""
    index_file = get_settings().static_dir / "index.html"
    if not index_file.is_file():
        raise NotFoundError("Frontend not built")
    document = index_file.read_text(encoding="utf-8")
    document = re.sub(r"<title>.*?</title>", "", document, flags=re.S)
    document = re.sub(r'<meta name="description"[^>]*>', "", document)
    return document.replace("</head>", "    " + build_seo_head(path) + "\n  </head>", 1)


def build_robots_txt(site_url: str | None = None) -> str:
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    lines = ["User-agent: *", "Allow: /", "Disallow: /api/"]
    if resolved_site_url:
        lines.append(f"Sitemap: {resolved_site_url}/sitemap.xml")
    return "\n".join(lines) + "\n"


def build_sitemap_xml(site_url: str | None = None) -> str:
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    if not resolved_site_url:
        raise NotFoundError("SITE_URL is not set")
    url_entries = "".join(
        f"<url><loc>{htmllib.escape(resolved_site_url + ('' if path == '/' else path))}</loc></url>"
        for path in SEO_PAGES
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{url_entries}</urlset>'
    )
