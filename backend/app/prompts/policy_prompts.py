"""Prompt templates and builders for return-policy extraction."""

GEMINI_SEARCH_POLICY_PROMPT = """Find the CURRENT OFFICIAL return policy of the store "{store}" in country {country}.
Use only the store's official pages (no forums, blogs, or aggregator sites).
Categories of interest: {cats}. List ALL product-specific exceptions the page mentions, not only these. Look for PRODUCT-SPECIFIC EXCEPTIONS
(e.g. electronics, large appliances, opened software, clearance items, food) and membership-tier benefits.
Return JSON only:
{{"default_days": standard return window in days, or null if not found,
 "counted_from": "purchase" or "delivery",
 "exceptions": [{{"match": ["keyword or category"], "days": number of days, 0 if not returnable, null if unclear, "note": "short"}}],
 "no_time_limit": true only if the page says most items can be returned at any time / with no deadline, else false,
 "member_note": "membership-tier benefits if any, or null",
 "conditions": "main conditions (original packaging, receipt required, ...)",
 "source_url": "URL of the policy page you used",
 "confidence": "high if read directly from the official page, low if unsure"}}
If you cannot find an official page, return default_days null and confidence low. Never invent numbers."""

TAVILY_EXTRACT_POLICY_PROMPT = """You are reading return-policy pages of the store "__STORE__" (country: __COUNTRY__).
Categories of interest: __CATS__. List ALL product-specific exceptions the page mentions, not only these.
Use ONLY the page text below. Do not use outside knowledge. If the text does not state a number, use null.
Return JSON only:
{"default_days": standard return window in days or null,
 "counted_from": "purchase" or "delivery",
 "exceptions": [{"match": ["keyword or category"], "days": number, 0 if not returnable, null if unclear, "note": "short"}],
 "no_time_limit": true only if the text says most items can be returned at any time / with no deadline, else false,
 "member_note": "membership-tier benefits if stated, or null",
 "conditions": "main conditions if stated",
 "source_url": "the URL of the page the answer came from (must be one of the URLs below)",
 "confidence": "high only if the text clearly states the standard window, otherwise low"}

PAGES:
__PAGES__"""


def format_item_categories(items: list[dict]) -> str:
    """Return a deduplicated, sorted comma-separated list of item categories."""
    return ", ".join(sorted({item.get("category", "other") for item in items})) or "any"


def build_gemini_search_prompt(store: str, country: str, items: list[dict]) -> str:
    return GEMINI_SEARCH_POLICY_PROMPT.format(
        store=store,
        country=country or "unknown",
        cats=format_item_categories(items),
    )


def build_tavily_extract_prompt(store: str, country: str, items: list[dict], pages: list[dict]) -> str:
    pages_block = "\n\n".join(f"URL: {page['url']}\n{page['text']}" for page in pages)
    return (
        TAVILY_EXTRACT_POLICY_PROMPT.replace("__STORE__", store)
        .replace("__COUNTRY__", country or "unknown")
        .replace("__CATS__", format_item_categories(items))
        .replace("__PAGES__", pages_block)
    )
