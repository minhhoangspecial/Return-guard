"""RFC 5545 iCalendar (.ics) reminder builder for receipt return deadlines."""
from datetime import date, datetime, timedelta, timezone

from app.core.config import REMINDER_ALARM_DAYS
from app.core.errors import ConflictError
from app.services.receipt_service import get_client_receipt_or_raise, serialize_receipt
from app.utils.text import sanitize_ics_text


def build_valarm_blocks(store_name: str, alarm_days: tuple[int, ...] = REMINDER_ALARM_DAYS) -> str:
    """Build VALARM blocks triggering N days before the return deadline."""
    return "".join(
        f"BEGIN:VALARM\r\n"
        f"ACTION:DISPLAY\r\n"
        f"DESCRIPTION:{days} day(s) left to return your {store_name} purchase\r\n"
        f"TRIGGER:-P{days}D\r\n"
        f"END:VALARM\r\n"
        for days in alarm_days
    )


def render_ics_document(receipt_id: int, store: str, deadline: date) -> str:
    """Render a complete VCALENDAR string for a single all-day return deadline event."""
    safe_store = sanitize_ics_text(store)
    alarms = build_valarm_blocks(safe_store)
    dtstamp = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    dtstart = f"{deadline:%Y%m%d}"
    dtend = f"{deadline + timedelta(days=1):%Y%m%d}"
    return (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "PRODID:-//ReturnGuard//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:returnguard-{receipt_id}@local\r\n"
        f"DTSTAMP:{dtstamp}\r\n"
        f"DTSTART;VALUE=DATE:{dtstart}\r\n"
        f"DTEND;VALUE=DATE:{dtend}\r\n"
        f"SUMMARY:Return deadline - {safe_store}\r\n"
        "DESCRIPTION:Estimated deadline. Please confirm with the store before returning.\r\n"
        f"{alarms}"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )


def build_receipt_ics(receipt_id: int, client_id: str) -> str:
    """Load a client's receipt, verify it has a deadline, and return its .ics payload."""
    receipt = serialize_receipt(get_client_receipt_or_raise(receipt_id, client_id))
    if not receipt["deadline"]:
        raise ConflictError("This receipt has no return deadline.")
    return render_ics_document(receipt_id, receipt["store"], date.fromisoformat(receipt["deadline"]))
