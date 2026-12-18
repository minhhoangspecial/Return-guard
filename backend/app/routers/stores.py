"""Public read-only endpoints for curated store return policy guides."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.services import store_guide_service

router = APIRouter(prefix="/api/stores", tags=["stores"])

CACHE_HEADERS = {"Cache-Control": "public, max-age=3600"}


def _serialize_summary(guide: dict) -> dict:
    policy = guide["policy"]
    return {
        "slug": guide["slug"],
        "name": guide["name"],
        "region": guide["region"],
        "default_country": guide["default_country"],
        "category": guide["category"],
        "summary": guide["summary"],
        "default_days": policy.get("default_days"),
        "no_time_limit": bool(policy.get("no_time_limit")),
        "counted_from": policy.get("counted_from", "purchase"),
        "exception_count": len(policy.get("exceptions") or []),
    }


@router.get("")
def list_stores():
    items = [_serialize_summary(guide) for guide in store_guide_service.list_store_guides()]
    return JSONResponse(items, headers=CACHE_HEADERS)


@router.get("/holiday-2026")
def get_holiday_2026():
    return JSONResponse(store_guide_service.get_holiday_2026_guide(), headers=CACHE_HEADERS)


@router.get("/{slug}")
def get_store(slug: str):
    guide = store_guide_service.get_store_guide_or_raise(slug)
    related = [
        _serialize_summary(item)
        for item in store_guide_service.list_store_guides()
        if item["slug"] != guide["slug"]
    ][:6]
    return JSONResponse({**guide, "related": related}, headers=CACHE_HEADERS)
