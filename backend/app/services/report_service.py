"""Error report creation and administrative review queries."""
from datetime import datetime, timezone
import json

from app.repositories import report_repo
from app.schemas.report import ReportIn
from app.services.receipt_service import get_client_receipt_or_raise, serialize_receipt

SNAPSHOT_FIELDS = ("store", "purchase_date", "policy", "deadline", "status", "items")


def _build_receipt_snapshot(receipt_id: int | None, client_id: str) -> str | None:
    """Capture extracted receipt metadata (never the image) for reproducing reported issues."""
    if receipt_id is None:
        return None
    receipt = serialize_receipt(get_client_receipt_or_raise(receipt_id, client_id))
    return json.dumps({field: receipt[field] for field in SNAPSHOT_FIELDS})


def create_report(body: ReportIn, client_id: str) -> None:
    """Persist a user error report along with an optional receipt snapshot."""
    snapshot = _build_receipt_snapshot(body.receipt_id, client_id)
    report_repo.insert_report(
        created_at=datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        client_id=client_id,
        receipt_id=body.receipt_id,
        kind=body.kind,
        message=body.message.strip(),
        contact=(body.contact or "").strip() or None,
        snapshot=snapshot,
    )


def list_admin_reports(limit: int = 200) -> list[dict]:
    """Return recent reports with parsed JSON snapshots for admin inspection."""
    rows = report_repo.list_recent_admin(limit=limit)
    return [
        {**dict(row), "snapshot": json.loads(row["snapshot"]) if row["snapshot"] else None}
        for row in rows
    ]
