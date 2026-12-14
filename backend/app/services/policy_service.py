"""Return-policy lookup, caching, and source verification."""
from datetime import datetime, timezone
import json

from google.genai import types

from app.clients.gemini_client import generate_content_with_retry
from app.clients.tavily_client import find_official_policy_pages
from app.core.config import POLICY_TTL_DAYS, settings
from app.prompts.policy_prompts import build_gemini_search_prompt, build_tavily_extract_prompt
from app.repositories import policy_cache_repo
from app.services.usage_service import enforce_daily_ai_cap
from app.utils.json_utils import extract_json_object
from app.utils.text import clean_store_name

POLICY_CACHE_VERSION = "v3"


def build_policy_cache_key(store: str, country: str) -> str:
    return f"{POLICY_CACHE_VERSION}|{store.lower()}|{(country or '').upper()}"


def load_fresh_cached_policy(cache_key: str) -> dict | None:
    """Return a cached high-confidence policy if it is still within the TTL window."""
    row = policy_cache_repo.get_cached_policy(cache_key)
    if not row:
        return None
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    age_days = (now_utc - datetime.fromisoformat(row["verified_at"])).days
    cached = json.loads(row["data"])
    if age_days < POLICY_TTL_DAYS and cached.get("confidence") == "high":
        cached["verified_at"] = row["verified_at"][:10]
        return cached
    return None


def _verify_tavily_policy_source(policy: dict, pages: list[dict]) -> dict:
    """Ensure the cited source_url matches one of the fetched official pages and note missing windows."""
    valid_urls = {page["url"] for page in pages}
    if policy.get("source_url") not in valid_urls:
        policy["source_url"] = None
        policy["confidence"] = "low"
    policy["checked_urls"] = [page["url"] for page in pages]
    if policy.get("default_days") is None and not policy.get("no_time_limit") and not policy.get("exceptions"):
        policy["lookup_note"] = "We found pages on the store's website, but they don't state a clear return window."
    return policy


def lookup_policy_via_tavily(store: str, country: str, items: list[dict]) -> dict:
    """Fetch official store pages with Tavily and extract policy JSON strictly from page text."""
    pages = find_official_policy_pages(store, country, settings.tavily_api_key or "")
    prompt = build_tavily_extract_prompt(store, country, items, pages)
    response = generate_content_with_retry(
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    policy = extract_json_object(response.text or "")
    return _verify_tavily_policy_source(policy, pages)


def _is_gemini_response_grounded(response) -> bool:
    """Return True only when Gemini returned Google Search grounding chunks."""
    try:
        return bool(response.candidates[0].grounding_metadata.grounding_chunks)
    except Exception:
        return False


def lookup_policy_via_gemini_search(store: str, country: str, items: list[dict]) -> dict:
    """Fallback lookup using Gemini's built-in Google Search grounding tool."""
    prompt = build_gemini_search_prompt(store, country, items)
    response = generate_content_with_retry(
        contents=prompt,
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    try:
        policy = extract_json_object(response.text or "")
    except Exception:
        policy = {"default_days": None, "exceptions": [], "confidence": "low", "source_url": None}
    if not _is_gemini_response_grounded(response):
        policy["confidence"] = "low"
    return policy


def lookup_policy(store: str, country: str, items: list[dict]) -> dict:
    """Resolve a store's return policy from cache or live official-source lookup."""
    normalized_store = clean_store_name(store)
    if len(normalized_store) < 2:
        raise ValueError("Please enter a store name")

    cache_key = build_policy_cache_key(normalized_store, country)
    cached = load_fresh_cached_policy(cache_key)
    if cached is not None:
        return cached

    enforce_daily_ai_cap()
    fetcher = lookup_policy_via_tavily if settings.tavily_api_key else lookup_policy_via_gemini_search
    policy = fetcher(normalized_store, country, items)

    now_iso = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    policy_cache_repo.upsert_cached_policy(cache_key, policy, now_iso)
    policy["verified_at"] = now_iso[:10]
    return policy
