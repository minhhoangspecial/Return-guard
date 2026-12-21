"""Server-side SEO metadata injection, structured JSON-LD, semantic SSR fallback, robots.txt, and sitemap.xml."""
import html as htmllib
import json
import re

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.services import store_guide_service

SEO_PAGES: dict[str, tuple[str, str]] = {
    "/": (
        "DoReturn — Free Return Deadline Calculator (Check Your Last Day to Return)",
        "Snap a receipt or pick a store to calculate your exact last day to return with product exceptions "
        "(electronics, appliances, holiday extensions) and free calendar reminders. No account needed.",
    ),
    "/stores": (
        "Return Deadline Calculators for 32 US & Canada Stores (2026 Exceptions) – DoReturn",
        "Free return deadline calculators and exception checkers for 32 major retailers including Costco, Walmart, "
        "Amazon, Best Buy, Target, IKEA, Apple, Home Depot, Lowe's, and Canadian Tire.",
    ),
    "/holiday-returns-2026": (
        "Christmas & Holiday Return Deadline Calculator 2026–2027 (Jan 2027 Cutoffs) – DoReturn",
        "Check extended 2026 Christmas & holiday return deadlines into January 2027 for Amazon, Walmart, Target, "
        "Best Buy, Apple, Costco, Sephora, TJ Maxx, and Indigo — export free calendar reminders.",
    ),
    "/disclaimer": (
        "Disclaimer – DoReturn",
        "DoReturn gives estimated return deadlines only. Read what the estimates can and cannot tell you.",
    ),
    "/terms": (
        "Terms of Use – DoReturn",
        "The terms for using DoReturn.",
    ),
    "/privacy": (
        "Privacy Policy – DoReturn",
        "What DoReturn collects from your receipts, how it is processed, and how to export or delete it.",
    ),
}

HOME_FAQS: tuple[tuple[str, str], ...] = (
    (
        "How does DoReturn find my return deadline?",
        "It reads the store and purchase date from your receipt, looks up the store's published return policy, "
        "and adds the return window to your purchase date. Every result shows where the policy came from and when it was checked.",
    ),
    (
        "Can I check a store's return policy without a receipt?",
        "Yes. Use Look up a store or browse our store guides, enter a store name and country to see the return window, "
        "product exceptions, and calculate your last return day from your purchase date.",
    ),
    (
        "Is the deadline guaranteed?",
        "No. Deadlines are estimates. Policies can change and may depend on membership level, location, season or "
        "the product. Always confirm with the store before relying on a date.",
    ),
    (
        "Do I need an account?",
        "No. DoReturn has no sign-up. Your receipts are kept under an anonymous ID in your browser, and you can "
        "export or delete your data at any time.",
    ),
    (
        "Is my receipt photo stored?",
        "We don't store the photo. It is processed only long enough to read the store, date and items, then discarded.",
    ),
)


def _json_ld_script(payload: dict) -> str:
    escaped_json = json.dumps(payload).replace("</", "<\\/")
    return f'<script type="application/ld+json">{escaped_json}</script>'


def build_json_ld_webapp(site_url: str, description: str) -> str:
    """Build Schema.org WebApplication JSON-LD script tag for the home page."""
    return _json_ld_script(
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": "DoReturn",
            "url": site_url,
            "description": description,
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any (web browser)",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    )


def build_json_ld_faq(faq_pairs: list[tuple[str, str]]) -> str:
    """Build Schema.org FAQPage JSON-LD script tag."""
    return _json_ld_script(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {"@type": "Answer", "text": answer},
                }
                for question, answer in faq_pairs
            ],
        }
    )


def build_json_ld_breadcrumbs(site_url: str, items: list[tuple[str, str]]) -> str:
    """Build Schema.org BreadcrumbList JSON-LD script tag."""
    return _json_ld_script(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": name,
                    "item": site_url + ("" if path == "/" else path),
                }
                for idx, (name, path) in enumerate(items, start=1)
            ],
        }
    )


def _format_window_label(policy: dict) -> str:
    default_days = policy.get("default_days")
    if default_days is None:
        return "No fixed return deadline for most items" if policy.get("no_time_limit") else "Varies by product"
    if default_days == 0:
        return "Non-returnable"
    origin = policy.get("counted_from", "purchase")
    unit = "day" if default_days == 1 else "days"
    return f"{default_days} {unit} from {origin}"


def _build_head_tags(
    *,
    path: str,
    title: str,
    description: str,
    site_url: str | None = None,
    extra_json_ld: list[str] | None = None,
) -> str:
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    escape = htmllib.escape

    tags = [
        f"<title>{escape(title)}</title>",
        f'<meta name="description" content="{escape(description)}" />',
        '<meta name="robots" content="index,follow,max-image-preview:large" />',
        '<meta property="og:type" content="website" />',
        '<meta property="og:site_name" content="DoReturn" />',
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
    if extra_json_ld:
        tags.extend(extra_json_ld)
    return "\n    ".join(tags)


def build_json_ld_howto(site_url: str) -> str:
    """Build Schema.org HowTo JSON-LD for calculating a return deadline on DoReturn."""
    return _json_ld_script(
        {
            "@context": "https://schema.org",
            "@type": "HowTo",
            "name": "How to calculate your exact store return deadline",
            "step": [
                {
                    "@type": "HowToStep",
                    "name": "Upload a receipt or select your store",
                    "text": "Snap a photo of your receipt or pick from 32 major US & Canadian retailers.",
                    "url": site_url,
                },
                {
                    "@type": "HowToStep",
                    "name": "Review product exceptions",
                    "text": "Check shorter return windows for electronics, appliances, phones, or holiday items.",
                    "url": f"{site_url}/stores",
                },
                {
                    "@type": "HowToStep",
                    "name": "Save free calendar reminders",
                    "text": "Export a 1-click ICS calendar alert for 7, 3, and 1 day before your return deadline.",
                    "url": f"{site_url}/holiday-returns-2026",
                },
            ],
        }
    )


def build_json_ld_store_itemlist(site_url: str) -> str:
    """Build Schema.org ItemList JSON-LD listing all 32 store return deadline calculators."""
    stores = store_guide_service.list_store_guides()
    return _json_ld_script(
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Store Return Deadline Calculators",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": f"{store['name']} Return Deadline Calculator",
                    "url": f"{site_url}/stores/{store['slug']}",
                }
                for idx, store in enumerate(stores, start=1)
            ],
        }
    )


def build_seo_head(path: str, site_url: str | None = None) -> str:
    """Generate per-route title, meta, OpenGraph, Twitter, canonical, and JSON-LD tags."""
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    title, description = SEO_PAGES[path]
    extra_ld: list[str] = []
    if path == "/":
        if resolved_site_url:
            extra_ld.append(build_json_ld_webapp(resolved_site_url, description))
            extra_ld.append(build_json_ld_howto(resolved_site_url))
        extra_ld.append(build_json_ld_faq(list(HOME_FAQS)))
    elif path == "/stores" and resolved_site_url:
        extra_ld.append(build_json_ld_breadcrumbs(resolved_site_url, [("Home", "/"), ("Store Return Policies", "/stores")]))
        extra_ld.append(build_json_ld_store_itemlist(resolved_site_url))
    elif path == "/holiday-returns-2026":
        if resolved_site_url:
            extra_ld.append(
                build_json_ld_breadcrumbs(
                    resolved_site_url,
                    [("Home", "/"), ("Store Return Policies", "/stores"), ("Holiday Returns 2026–2027", "/holiday-returns-2026")],
                )
            )
        holiday_faqs = [(item["q"], item["a"]) for item in store_guide_service.get_holiday_2026_guide().get("faqs", [])]
        if holiday_faqs:
            extra_ld.append(build_json_ld_faq(holiday_faqs))
    return _build_head_tags(
        path=path,
        title=title,
        description=description,
        site_url=resolved_site_url,
        extra_json_ld=extra_ld,
    )


def _short_window_badge(policy: dict) -> str:
    default_days = policy.get("default_days")
    first_exc = (policy.get("exceptions") or [None])[0]
    exc_days = first_exc.get("days") if isinstance(first_exc, dict) else None
    if default_days is None and policy.get("no_time_limit"):
        return f"No Limit / {exc_days}d Exceptions" if exc_days else "No Time Limit"
    if default_days:
        return f"{default_days}-Day Window / {exc_days}d Exceptions" if exc_days and exc_days != default_days else f"{default_days}-Day Window"
    return "Return Window & Exceptions"


def build_store_seo_head(guide: dict, site_url: str | None = None) -> str:
    """Generate SEO head tags and structured JSON-LD targeting high-intent calculator queries."""
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    path = f"/stores/{guide['slug']}"
    badge = _short_window_badge(guide["policy"])
    title = f"{guide['name']} Return Deadline Calculator ({badge}) – DoReturn"
    description = f"Calculate your exact last day to return at {guide['name']}. {guide['summary']} Export free calendar reminders."
    extra_ld: list[str] = []
    if resolved_site_url:
        extra_ld.append(
            build_json_ld_breadcrumbs(
                resolved_site_url,
                [("Home", "/"), ("Store Return Policies", "/stores"), (guide["name"], path)],
            )
        )
    faq_pairs = [(item["q"], item["a"]) for item in guide.get("faqs", [])]
    if faq_pairs:
        extra_ld.append(build_json_ld_faq(faq_pairs))
    return _build_head_tags(
        path=path,
        title=title,
        description=description,
        site_url=resolved_site_url,
        extra_json_ld=extra_ld,
    )


def _render_home_ssr_body() -> str:
    escape = htmllib.escape
    stores = store_guide_service.list_store_guides()
    store_links = "".join(
        f'<li><a href="/stores/{escape(store["slug"])}">{escape(store["name"])} Return Policy</a></li>'
        for store in stores
    )
    faq_html = "".join(
        f"<h3>{escape(q)}</h3><p>{escape(a)}</p>"
        for q, a in HOME_FAQS
    )
    return (
        "<main>"
        "<h1>DoReturn — Free Return Deadline Calculator &amp; Receipt Return Tracker</h1>"
        "<p>Take or upload a photo of your receipt, check the store's published return policy and product exceptions, "
        "calculate your exact last day to return, and export free calendar reminders (7, 3, and 1 days before).</p>"
        '<p><a href="/stores">Browse popular store return policies &amp; calculators</a> · '
        '<a href="/holiday-returns-2026">Holiday Return Deadlines 2026–2027</a></p>'
        f"<h2>Popular Store Return Policies</h2><ul>{store_links}</ul>"
        f"<h2>Frequently Asked Questions</h2>{faq_html}"
        "</main>"
    )


def _render_stores_directory_ssr_body() -> str:
    escape = htmllib.escape
    items = []
    for store in store_guide_service.list_store_guides():
        window = _format_window_label(store["policy"])
        items.append(
            f'<li><a href="/stores/{escape(store["slug"])}">'
            f'{escape(store["name"])} Return Policy ({escape(store["region"])})</a> — '
            f"{escape(window)}. {escape(store['summary'])}</li>"
        )
    return (
        "<main>"
        '<nav><a href="/">Home</a> / Store Return Policies</nav>'
        "<h1>Store Return Policies &amp; Return Deadline Calculators</h1>"
        "<p>Check standard return windows, electronics exceptions, and calculate your exact return deadline "
        "for major US and Canadian stores.</p>"
        f"<ul>{''.join(items)}</ul>"
        "</main>"
    )


def _format_exception_li(exc: dict) -> str:
    escape = htmllib.escape
    terms = escape(", ".join(exc.get("match") or []))
    days = exc.get("days")
    if days == 0:
        window = "Not returnable"
    elif days:
        window = f"{days} days"
    else:
        window = "Special terms"
    note = exc.get("note")
    note_suffix = f" — {escape(note)}" if note else ""
    return f"<li><strong>{terms}</strong>: {window}{note_suffix}</li>"


def _render_store_guide_ssr_body(guide: dict) -> str:
    escape = htmllib.escape
    policy = guide["policy"]
    window = _format_window_label(policy)
    exceptions_html = "".join(_format_exception_li(exc) for exc in (policy.get("exceptions") or []))
    faqs_html = "".join(
        f"<h3>{escape(item['q'])}</h3><p>{escape(item['a'])}</p>"
        for item in (guide.get("faqs") or [])
    )
    other_links = "".join(
        f'<li><a href="/stores/{escape(item["slug"])}">{escape(item["name"])} Return Policy</a></li>'
        for item in store_guide_service.list_store_guides()
        if item["slug"] != guide["slug"]
    )
    source_html = (
        f'<p><a href="{escape(policy["source_url"])}" rel="noreferrer">Official {escape(guide["name"])} return policy page</a></p>'
        if policy.get("source_url")
        else ""
    )
    return (
        "<main>"
        '<nav><a href="/">Home</a> / <a href="/stores">Store Return Policies</a> / '
        f"{escape(guide['name'])}</nav>"
        f"<h1>{escape(guide['name'])} Return Policy &amp; Deadline Calculator</h1>"
        f"<p>{escape(guide['summary'])}</p>"
        f"<h2>Standard Return Window</h2><p>{escape(window)}</p>"
        + (f"<h2>Product Exceptions</h2><ul>{exceptions_html}</ul>" if exceptions_html else "")
        + (f"<h2>Conditions</h2><p>{escape(policy['conditions'])}</p>" if policy.get("conditions") else "")
        + source_html
        + (f"<h2>Frequently Asked Questions</h2>{faqs_html}" if faqs_html else "")
        + f"<h2>Other Store Return Policies</h2><ul>{other_links}</ul>"
        "</main>"
    )


def _render_holiday_2026_ssr_body() -> str:
    escape = htmllib.escape
    guide = store_guide_service.get_holiday_2026_guide()
    rows_html = "".join(
        f'<li><a href="/stores/{escape(item["slug"])}"><strong>{escape(item["name"])}</strong></a>: '
        f"{escape(item['purchase_window'])} → <strong>{escape(item['deadline_label'])}</strong>. "
        f"{escape(item['exceptions'])}</li>"
        for item in guide.get("stores", [])
    )
    faqs_html = "".join(
        f"<h3>{escape(item['q'])}</h3><p>{escape(item['a'])}</p>"
        for item in guide.get("faqs", [])
    )
    return (
        "<main>"
        '<nav><a href="/">Home</a> / <a href="/stores">Store Return Policies</a> / Holiday Returns 2026–2027</nav>'
        f"<h1>{escape(guide['title'])}</h1>"
        f"<p>{escape(guide['subtitle'])}</p>"
        f"<ul>{rows_html}</ul>"
        f"<h2>Holiday Return Policy FAQ</h2>{faqs_html}"
        "</main>"
    )


def _inject_into_index_html(head_tags: str, root_fallback_html: str = "") -> str:
    index_file = get_settings().static_dir / "index.html"
    if not index_file.is_file():
        raise NotFoundError("Frontend not built")
    document = index_file.read_text(encoding="utf-8")
    document = re.sub(r"<title>.*?</title>", "", document, flags=re.S)
    document = re.sub(r'<meta name="description"[^>]*>', "", document)
    document = document.replace("</head>", "    " + head_tags + "\n  </head>", 1)
    if root_fallback_html:
        document = document.replace('<div id="root"></div>', f'<div id="root">{root_fallback_html}</div>', 1)
    return document


def render_seo_html(path: str) -> str:
    """Inject route-specific SEO head tags and crawler-friendly HTML fallback into index.html."""
    head_tags = build_seo_head(path)
    fallback = ""
    if path == "/":
        fallback = _render_home_ssr_body()
    elif path == "/stores":
        fallback = _render_stores_directory_ssr_body()
    elif path == "/holiday-returns-2026":
        fallback = _render_holiday_2026_ssr_body()
    return _inject_into_index_html(head_tags, fallback)


def render_store_seo_html(slug: str) -> str:
    """Inject store-specific SEO head tags, JSON-LD, and crawler HTML into index.html."""
    guide = store_guide_service.get_store_guide_or_raise(slug)
    head_tags = build_store_seo_head(guide)
    fallback = _render_store_guide_ssr_body(guide)
    return _inject_into_index_html(head_tags, fallback)


def build_robots_txt(site_url: str | None = None) -> str:
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    lines = ["User-agent: *", "Allow: /", "Disallow: /api/"]
    if resolved_site_url:
        lines.append(f"Sitemap: {resolved_site_url}/sitemap.xml")
    return "\n".join(lines) + "\n"


def list_sitemap_paths() -> list[str]:
    """Return every indexable site path in deterministic order."""
    store_paths = [f"/stores/{guide['slug']}" for guide in store_guide_service.list_store_guides()]
    return ["/", "/stores", "/holiday-returns-2026", *store_paths, "/disclaimer", "/terms", "/privacy"]


def build_sitemap_xml(site_url: str | None = None) -> str:
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    if not resolved_site_url:
        raise NotFoundError("SITE_URL is not set")
    holiday_updated = store_guide_service.get_holiday_2026_guide().get("updated") or "2026-12-17"
    store_lastmod = {
        f"/stores/{guide['slug']}": (guide.get("policy") or {}).get("verified_at") or holiday_updated
        for guide in store_guide_service.list_store_guides()
    }
    latest_mod = max([holiday_updated, *store_lastmod.values()])
    entries = []
    for path in list_sitemap_paths():
        loc = htmllib.escape(resolved_site_url + ("" if path == "/" else path))
        if path == "/":
            lastmod, freq, prio = latest_mod, "weekly", "1.0"
        elif path in ("/stores", "/holiday-returns-2026"):
            lastmod, freq, prio = (holiday_updated if path == "/holiday-returns-2026" else latest_mod), "weekly", "0.9"
        elif path.startswith("/stores/"):
            lastmod, freq, prio = store_lastmod.get(path, holiday_updated), "monthly", "0.8"
        else:
            lastmod, freq, prio = holiday_updated, "yearly", "0.3"
        entries.append(
            f"<url><loc>{loc}</loc><lastmod>{htmllib.escape(lastmod)}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{"".join(entries)}</urlset>'
    )


def build_llms_txt(site_url: str | None = None) -> str:
    """Publish a concise llms.txt directory so AI search engines accurately cite DoReturn calculators."""
    resolved_site_url = get_settings().site_url if site_url is None else site_url
    base = resolved_site_url or "https://doreturn.com"
    lines = [
        "# DoReturn",
        "",
        "> Free online return deadline calculator and receipt return tracker for US & Canadian stores. No account required.",
        "",
        "## Core Tools & Guides",
        f"- [Receipt Return Deadline Calculator]({base}/): Upload or photograph a receipt to calculate your exact last day to return with product exceptions and 1-click calendar reminders.",
        f"- [32 Store Return Deadline Calculators]({base}/stores): Browse return windows, electronics limits, and calculators for major US & Canadian retailers.",
        f"- [Holiday Return Deadlines 2026–2027]({base}/holiday-returns-2026): Extended Christmas & holiday return cutoffs into January 2027.",
        "",
        "## Store Calculators",
    ]
    for store in store_guide_service.list_store_guides():
        window = _format_window_label(store["policy"])
        lines.append(f"- [{store['name']} Return Policy]({base}/stores/{store['slug']}): {window}. {store['summary']}")
    return "\n".join(lines) + "\n"
