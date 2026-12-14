"""Admin-only endpoints guarded by X-Admin-Token."""
from fastapi import APIRouter, Depends

from app.core.security import require_admin_token
from app.services import report_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/reports", dependencies=[Depends(require_admin_token)])
def list_admin_reports():
    return report_service.list_admin_reports()
