"""Text sanitization helpers for store names and calendar exports."""
import re


def clean_store_name(name: str) -> str:
    """Keep letters, digits, and safe punctuation before passing a store name to search/prompts."""
    cleaned = re.sub(r"[^\w &'’.,\-]", " ", name or "")
    return re.sub(r"\s+", " ", cleaned).strip()[:80]


def sanitize_ics_text(text: str) -> str:
    """Strip characters that break RFC 5545 iCalendar fields."""
    return re.sub(r"[\r\n,;\\]", " ", text or "")[:100]
