"""Receipt OCR scanning endpoint."""
from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.core.rate_limit import enforce_rate_limit
from app.core.security import require_client_id
from app.services.scan_service import scan_receipt_image

router = APIRouter(prefix="/api", tags=["scan"])


@router.post("/scan")
def scan_receipt(
    request: Request,
    file: UploadFile = File(...),
    client_id: str = Depends(require_client_id),
):
    enforce_rate_limit(request, client_id, "scan", per_client=15, per_ip=40)
    return scan_receipt_image(file, content_length_header=request.headers.get("content-length"))
