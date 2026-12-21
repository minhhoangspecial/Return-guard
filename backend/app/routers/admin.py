"""Admin-only endpoints guarded by X-Admin-Token."""
from fastapi import APIRouter, Depends, Query

from app.core.security import require_admin_token
from app.repositories import analytics_repo
from app.services import report_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/reports", dependencies=[Depends(require_admin_token)])
def list_admin_reports():
    return report_service.list_admin_reports()


@router.get("/stats", dependencies=[Depends(require_admin_token)])
def get_admin_stats(days: int = Query(default=30, ge=1, le=365)):
    return analytics_repo.get_traffic_stats(days)
