"""User data export and erasure endpoints."""
from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.core.security import require_client_id
from app.services import privacy_service

router = APIRouter(prefix="/api/me", tags=["privacy"])


@router.get("/export")
def export_my_data(client_id: str = Depends(require_client_id)):
    payload = privacy_service.export_client_data_json(client_id)
    return Response(
        payload,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="returnguard-data.json"'},
    )


@router.delete("")
def delete_my_data(client_id: str = Depends(require_client_id)):
    privacy_service.delete_client_data(client_id)
    return {"ok": True}
