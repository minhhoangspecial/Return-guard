"""Tavily web search and content extraction client for finding official store policy pages."""
import re
from urllib.parse import urlparse

import httpx

STOP_WORDS = frozenset({"the", "inc", "llc", "store", "stores", "wholesale", "co", "company"})
COUNTRY_TLD_MAP = {"GB": "co.uk", "UK": "co.uk"}
MIN_SNIPPET_CHARS = 1500
MAX_PAGE_CHARS = 9000
MAX_OFFICIAL_PAGES = 3
TAVILY_TIMEOUT_SECONDS = 60


def extract_store_tokens(store: str) -> list[str]:
    """Tokenize a store name into lowercase alphanumeric terms, dropping corporate stop words."""
    return [token for token in re.findall(r"[a-z0-9]+", store.lower()) if token not in STOP_WORDS]


def build_search_payloads(store: str, country: str) -> tuple[list[str], str, list[dict]]:
    """Build two-pass Tavily search payloads: open search first, then store-domain-scoped search."""
    tokens = extract_store_tokens(store)
    name = " ".join(tokens) or store
    base = "".join(tokens)
    country_code = (country or "").upper()

    payloads = [
        {"query": f"{name} return policy", "max_results": 8, "include_raw_content": True},
    ]
    if base:
        tld = COUNTRY_TLD_MAP.get(country_code, country_code.lower())
        domains = [f"{base}.com"]
        if country_code and country_code != "US":
            domains.append(f"{base}.{tld}")
        payloads.append(
            {
                "query": f"{name} return policy",
                "max_results": 5,
                "include_raw_content": True,
                "include_domains": domains,
            }
        )
    return tokens, base, payloads


def is_official_host(host: str, tokens: list[str], base: str) -> bool:
    """Check whether a result hostname appears to belong to the store itself."""
    if not tokens:
        return False
    normalized_host = host.lower().replace("-", "")
    return base in normalized_host or tokens[0] in normalized_host


def post_tavily(endpoint: str, payload: dict, api_key: str) -> dict:
    """Send a JSON POST request to a Tavily REST endpoint."""
    response = httpx.post(
        f"https://api.tavily.com/{endpoint}",
        headers={"Authorization": f"Bearer {api_key}"},
        json=payload,
        timeout=TAVILY_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


def resolve_page_text(result_item: dict, api_key: str) -> str:
    """Use search raw_content/content, falling back to Tavily extract when only a short snippet was returned."""
    text = result_item.get("raw_content") or result_item.get("content") or ""
    if len(text) < MIN_SNIPPET_CHARS:
        try:
            extracted = post_tavily("extract", {"urls": [result_item["url"]]}, api_key).get("results", [])
            if extracted:
                text = extracted[0].get("raw_content") or text
        except Exception:
            pass
    return text


def find_official_policy_pages(store: str, country: str, api_key: str) -> list[dict]:
    """Search Tavily and return up to 3 text-extracted pages belonging to the store's official domain."""
    tokens, base, payloads = build_search_payloads(store, country)
    seen_hosts: list[str] = []

    for payload in payloads:
        pages: list[dict] = []
        for item in post_tavily("search", payload, api_key).get("results", []):
            url = item.get("url", "")
            host = urlparse(url).netloc.lower()
            seen_hosts.append(host)
            if not is_official_host(host, tokens, base):
                continue
            text = resolve_page_text(item, api_key)
            if text.strip():
                pages.append({"url": url, "text": text[:MAX_PAGE_CHARS]})
        if pages:
            return pages[:MAX_OFFICIAL_PAGES]

    hosts_summary = ", ".join(sorted(set(seen_hosts))[:6]) or "no results"
    raise RuntimeError(f"No official policy page found for this store (search returned: {hosts_summary})")
