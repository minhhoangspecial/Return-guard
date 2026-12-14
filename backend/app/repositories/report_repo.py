"""Persistence queries for user-submitted error reports."""
import sqlite3

from app.db.database import get_connection


def insert_report(
    *,
    created_at: str,
    client_id: str,
    receipt_id: int | None,
    kind: str,
    message: str,
    contact: str | None,
    snapshot: str | None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO reports(created_at, client_id, receipt_id, kind, message, contact, snapshot) "
            "VALUES(?,?,?,?,?,?,?)",
            (created_at, client_id, receipt_id, kind, message, contact, snapshot),
        )


def list_by_client(client_id: str) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT created_at, receipt_id, kind, message, contact FROM reports WHERE client_id=?",
            (client_id,),
        ).fetchall()


def list_recent_admin(limit: int = 200) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id, created_at, receipt_id, kind, message, contact, snapshot "
            "FROM reports ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()


def delete_all_for_client(client_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM reports WHERE client_id=?", (client_id,))
