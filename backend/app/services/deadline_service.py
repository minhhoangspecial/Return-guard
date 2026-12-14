"""Pure domain calculations for per-item and overall return deadlines."""
from datetime import date, timedelta


def match_item_exception(item: dict, exceptions: list[dict], default_days: int | None) -> tuple[int | None, str | None]:
    """Find the first matching product exception for an item, or fall back to default_days."""
    item_name = (item.get("name") or "").lower()
    item_category = (item.get("category") or "other").lower()
    for exception in exceptions:
        keywords = [keyword.lower() for keyword in exception.get("match", [])]
        if item_category in keywords or any(keyword in item_name for keyword in keywords):
            return exception.get("days"), exception.get("note")
    return default_days, None


def compute_item_deadline(purchase_date: date, item: dict, exceptions: list[dict], default_days: int | None) -> dict:
    """Compute the deadline entry for a single receipt line item."""
    days, note = match_item_exception(item, exceptions, default_days)
    deadline = (purchase_date + timedelta(days=days)).isoformat() if days else None
    return {
        "name": item.get("name"),
        "category": item.get("category", "other"),
        "days": days,
        "deadline": deadline,
        "note": note,
    }


def resolve_receipt_status(deadline: str | None, policy: dict) -> str:
    """Classify the overall returnability status of a receipt."""
    if deadline:
        return "ok"
    if policy.get("default_days") is None:
        return "no_limit" if policy.get("no_time_limit") else "unknown"
    return "non_returnable"


def compute_deadlines(purchase_date: date, policy: dict, items: list[dict]) -> dict:
    """Compute per-item deadlines, earliest overall deadline, and returnability status."""
    default_days = policy.get("default_days")
    exceptions = policy.get("exceptions", [])
    per_item = [compute_item_deadline(purchase_date, item, exceptions, default_days) for item in items]

    item_deadlines = [entry["deadline"] for entry in per_item if entry["deadline"]]
    if not item_deadlines and default_days:
        item_deadlines = [(purchase_date + timedelta(days=default_days)).isoformat()]

    earliest_deadline = min(item_deadlines) if item_deadlines else None
    status = resolve_receipt_status(earliest_deadline, policy)
    return {"deadline": earliest_deadline, "status": status, "items": per_item}


def days_until_deadline(deadline_iso: str | None) -> int | None:
    """Return signed days remaining until deadline_iso (negative means expired)."""
    if not deadline_iso:
        return None
    return (date.fromisoformat(deadline_iso) - date.today()).days
