"""Receipt CRUD, manual policy override, recheck, and calendar export endpoints."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from app.core.rate_limit import enforce_rate_limit
from app.core.security import require_client_id
from app.schemas.receipt import PolicyIn, ReceiptIn
from app.services import calendar_service, receipt_service

router = APIRouter(prefix="/api/receipts", tags=["receipts"])


@router.get("")
def list_receipts(client_id: str = Depends(require_client_id)):
    return receipt_service.list_client_receipts(client_id)


@router.post("")
def create_receipt(
    request: Request,
    body: ReceiptIn,
    client_id: str = Depends(require_client_id),
):
    enforce_rate_limit(request, client_id, "policy", per_client=30, per_ip=60)
    return receipt_service.create_receipt(body, client_id)


@router.put("/{receipt_id}/policy")
def set_receipt_policy(
    receipt_id: int,
    body: PolicyIn,
    client_id: str = Depends(require_client_id),
):
    return receipt_service.update_manual_policy(receipt_id, body, client_id)


@router.post("/{receipt_id}/recheck")
def recheck_receipt_policy(
    request: Request,
    receipt_id: int,
    client_id: str = Depends(require_client_id),
):
    enforce_rate_limit(request, client_id, "policy", per_client=30, per_ip=60)
    return receipt_service.recheck_receipt_policy(receipt_id, client_id)


@router.delete("/{receipt_id}")
def delete_receipt(receipt_id: int, client_id: str = Depends(require_client_id)):
    receipt_service.delete_client_receipt(receipt_id, client_id)
    return {"ok": True}


@router.get("/{receipt_id}/ics")
def download_receipt_ics(receipt_id: int, client_id: str = Depends(require_client_id)):
    ics_body = calendar_service.build_receipt_ics(receipt_id, client_id)
    return Response(
        ics_body,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="return-{receipt_id}.ics"'},
    )
