"""Receipt lifecycle, serialization, manual policy updates, and recheck workflows."""
from datetime import date, datetime, timezone
import json
import sqlite3

from app.core.config import MAX_RECEIPTS_PER_USER
from app.core.errors import (
    AppError,
    ConflictError,
    ExternalServiceError,
    NotFoundError,
    ValidationError,
    describe_external_error,
)
from app.repositories import receipt_repo
from app.schemas.receipt import PolicyIn, ReceiptIn
from app.services.deadline_service import compute_deadlines, days_until_deadline
from app.services.policy_service import lookup_policy


def serialize_receipt(row: sqlite3.Row) -> dict:
    """Convert a SQLite receipt row into the public API response shape."""
    result = json.loads(row["result"])
    policy = json.loads(row["policy"])
    return {
        "id": row["id"],
        "store": row["store"],
        "purchase_date": row["purchase_date"],
        "total": row["total"],
        "currency": row["currency"],
        "policy": policy,
        "deadline": result["deadline"],
        "status": result["status"],
        "items": result["items"],
        "days_left": days_until_deadline(result["deadline"]),
    }


def get_client_receipt_or_raise(receipt_id: int, client_id: str) -> sqlite3.Row:
    """Fetch a receipt owned by client_id or raise NotFoundError."""
    row = receipt_repo.get_by_id_for_client(receipt_id, client_id)
    if not row:
        raise NotFoundError("Receipt not found")
    return row


def _recompute_and_save_policy(receipt_id: int, row: sqlite3.Row, policy: dict) -> dict:
    """Recalculate deadlines for a receipt under a new policy and persist both."""
    purchase_date = date.fromisoformat(row["purchase_date"])
    items = json.loads(row["items"])
    result = compute_deadlines(purchase_date, policy, items)
    updated_row = receipt_repo.update_policy_and_result(receipt_id, policy, result)
    return serialize_receipt(updated_row)


def _lookup_policy_or_fallback(store: str, country: str, items: list[dict]) -> dict:
    """Look up an official policy, returning an unverified fallback object if lookup fails."""
    try:
        return lookup_policy(store, country, items)
    except AppError as exc:
        return {
            "default_days": None,
            "exceptions": [],
            "confidence": "unverified",
            "lookup_error": exc.message,
        }
    except Exception as exc:
        return {
            "default_days": None,
            "exceptions": [],
            "confidence": "unverified",
            "lookup_error": describe_external_error(exc),
        }


def create_receipt(body: ReceiptIn, client_id: str) -> dict:
    """Validate receipt constraints, look up policy (with fallback), compute deadlines, and persist."""
    if body.purchase_date > date.today():
        raise ValidationError("The purchase date cannot be in the future.")
    if receipt_repo.count_by_client(client_id) >= MAX_RECEIPTS_PER_USER:
        raise ConflictError("You've reached the receipt limit. Delete some old receipts first.")

    policy = _lookup_policy_or_fallback(body.store, body.country or "", body.items)
    result = compute_deadlines(body.purchase_date, policy, body.items)
    row = receipt_repo.insert_receipt(
        store=body.store,
        purchase_date=body.purchase_date.isoformat(),
        country=body.country,
        total=body.total,
        currency=body.currency,
        items=body.items,
        policy=policy,
        result=result,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        client_id=client_id,
    )
    return serialize_receipt(row)


def _build_manual_policy(body: PolicyIn, existing_policy: dict) -> dict:
    """Construct a normalized manual policy dict preserving non-editable source metadata."""
    normalized_exceptions = [
        {
            **exception.model_dump(),
            "match": [keyword.strip().lower() for keyword in exception.match if keyword.strip()],
        }
        for exception in body.exceptions
    ]
    return {
        "default_days": body.default_days,
        "no_time_limit": body.no_time_limit,
        "counted_from": "purchase",
        "exceptions": normalized_exceptions,
        "member_note": existing_policy.get("member_note"),
        "conditions": body.conditions,
        "source_url": existing_policy.get("source_url"),
        "confidence": "manual",
        "verified_at": date.today().isoformat(),
    }


def update_manual_policy(receipt_id: int, body: PolicyIn, client_id: str) -> dict:
    """Save a user-entered return policy and recompute deadlines."""
    row = get_client_receipt_or_raise(receipt_id, client_id)
    existing_policy = json.loads(row["policy"])
    manual_policy = _build_manual_policy(body, existing_policy)
    return _recompute_and_save_policy(receipt_id, row, manual_policy)


def recheck_receipt_policy(receipt_id: int, client_id: str) -> dict:
    """Retry official policy lookup without overwriting a manual policy unless verified."""
    row = get_client_receipt_or_raise(receipt_id, client_id)
    existing_policy = json.loads(row["policy"])
    try:
        fresh_policy = lookup_policy(row["store"], row["country"] or "", json.loads(row["items"]))
    except ExternalServiceError as exc:
        raise ExternalServiceError(f"Could not look up the policy: {exc.message}") from exc
    except AppError:
        raise
    except Exception as exc:
        raise ExternalServiceError(f"Could not look up the policy: {describe_external_error(exc)}") from exc

    if existing_policy.get("confidence") == "manual" and fresh_policy.get("confidence") != "high":
        raise ConflictError("Couldn't verify an official policy, so your entered policy was kept.")
    return _recompute_and_save_policy(receipt_id, row, fresh_policy)


def list_client_receipts(client_id: str) -> list[dict]:
    """Return all client receipts ordered soonest deadline first, with undated receipts last."""
    serialized = [serialize_receipt(row) for row in receipt_repo.list_by_client(client_id)]
    return sorted(
        serialized,
        key=lambda item: (item["days_left"] is None, item["days_left"] if item["days_left"] is not None else 0),
    )


def delete_client_receipt(receipt_id: int, client_id: str) -> None:
    receipt_repo.delete_for_client(receipt_id, client_id)
