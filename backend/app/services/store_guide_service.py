"""Curated popular store return policy guides and holiday schedule powering /stores pages and API."""
from functools import lru_cache
import json
from pathlib import Path

from app.core.errors import NotFoundError

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
STORE_GUIDES_PATH = DATA_DIR / "store_guides.json"
HOLIDAY_2026_PATH = DATA_DIR / "holiday_2026.json"


@lru_cache(maxsize=1)
def _load_store_guides_tuple() -> tuple[dict, ...]:
    raw = json.loads(STORE_GUIDES_PATH.read_text(encoding="utf-8"))
    return tuple(raw)


@lru_cache(maxsize=1)
def get_holiday_2026_guide() -> dict:
    """Return the curated 2026–2027 holiday return-deadline dataset."""
    return json.loads(HOLIDAY_2026_PATH.read_text(encoding="utf-8"))


def list_store_guides() -> list[dict]:
    """Return all curated store guides in display order."""
    return list(_load_store_guides_tuple())


def get_store_guide_by_slug(slug: str) -> dict | None:
    """Look up a curated store guide by URL slug, or return None."""
    normalized = (slug or "").strip().lower()
    for guide in _load_store_guides_tuple():
        if guide["slug"] == normalized:
            return guide
    return None


def get_store_guide_or_raise(slug: str) -> dict:
    """Return a curated store guide by slug or raise NotFoundError."""
    guide = get_store_guide_by_slug(slug)
    if guide is None:
        raise NotFoundError("Store guide not found")
    return guide
