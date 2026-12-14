"""User error report submission endpoint."""
from fastapi import APIRouter, Depends, Request

from app.core.rate_limit import enforce_rate_limit
from app.core.security import require_client_id
from app.schemas.report import ReportIn
from app.services import report_service

router = APIRouter(prefix="/api", tags=["reports"])


@router.post("/reports")
def create_report(
    request: Request,
    body: ReportIn,
    client_id: str = Depends(require_client_id),
):
    enforce_rate_limit(request, client_id, "report", per_client=10, per_ip=30)
    report_service.create_report(body, client_id)
    return {"ok": True}
