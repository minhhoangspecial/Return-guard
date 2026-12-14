"""Receipt OCR scanning endpoint."""
from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.core.config import MAX_UPLOAD_BYTES
from app.core.rate_limit import enforce_rate_limit
from app.core.security import require_client_id
from app.services import scan_service

router = APIRouter(prefix="/api", tags=["scan"])


@router.post("/scan")
def scan_receipt(
    request: Request,
    file: UploadFile = File(...),
    client_id: str = Depends(require_client_id),
):
    enforce_rate_limit(request, client_id, "scan", per_client=15, per_ip=40)
    content_length = request.headers.get("content-length")
    scan_service.validate_upload_metadata(file.content_type, content_length_header=content_length)
    image_bytes = file.file.read(MAX_UPLOAD_BYTES + 1)
    return scan_service.scan_receipt_image(image_bytes, file.content_type)
