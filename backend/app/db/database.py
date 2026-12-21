"""SQLite connection factory and schema bootstrap."""
from collections.abc import Iterator
from contextlib import contextmanager
import sqlite3

from app.core.config import get_settings

SCHEMA_STATEMENTS = (
    """CREATE TABLE IF NOT EXISTS receipts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store TEXT,
        purchase_date TEXT,
        country TEXT,
        total REAL,
        currency TEXT,
        items TEXT,
        policy TEXT,
        result TEXT,
        created_at TEXT,
        client_id TEXT
    )""",
    "CREATE TABLE IF NOT EXISTS policy_cache(key TEXT PRIMARY KEY, data TEXT, verified_at TEXT)",
    "CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY, n INTEGER)",
    """CREATE TABLE IF NOT EXISTS reports(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT,
        client_id TEXT,
        receipt_id INTEGER,
        kind TEXT,
        message TEXT,
        contact TEXT,
        snapshot TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS page_views(
        day TEXT NOT NULL,
        path TEXT NOT NULL,
        is_bot INTEGER NOT NULL DEFAULT 0,
        hits INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, path, is_bot)
    )""",
    """CREATE TABLE IF NOT EXISTS referrers(
        day TEXT NOT NULL,
        host TEXT NOT NULL,
        hits INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, host)
    )""",
)


@contextmanager
def get_connection(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with dict-like Row access, commit/rollback, and always close."""
    conn = sqlite3.connect(db_path or get_settings().db_path)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def _ensure_receipts_client_id_column(conn: sqlite3.Connection) -> None:
    """Migrate older databases that predate the receipts.client_id column."""
    columns = [row[1] for row in conn.execute("PRAGMA table_info(receipts)")]
    if "client_id" not in columns:
        conn.execute("ALTER TABLE receipts ADD COLUMN client_id TEXT")


def init_db(db_path: str | None = None) -> None:
    """Create all tables and apply lightweight schema migrations if needed."""
    with get_connection(db_path) as conn:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
        _ensure_receipts_client_id_column(conn)
