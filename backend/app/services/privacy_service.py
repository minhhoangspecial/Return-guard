"""User data portability (export) and erasure (delete) services."""
import json

from app.repositories import receipt_repo, report_repo
from app.services.receipt_service import serialize_receipt


def export_client_data_json(client_id: str) -> str:
    """Serialize all receipts and reports belonging to client_id into formatted JSON."""
    receipts = [serialize_receipt(row) for row in receipt_repo.list_by_client(client_id)]
    reports = [dict(row) for row in report_repo.list_by_client(client_id)]
    return json.dumps({"receipts": receipts, "reports": reports}, indent=2)


def delete_client_data(client_id: str) -> None:
    """Erase all receipts and error reports associated with client_id."""
    receipt_repo.delete_all_for_client(client_id)
    report_repo.delete_all_for_client(client_id)
