"""Persistence queries for user receipts."""
import json
import sqlite3

from app.db.database import get_connection


def count_by_client(client_id: str) -> int:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) FROM receipts WHERE client_id=?", (client_id,)).fetchone()
        return int(row[0])


def insert_receipt(
    *,
    store: str,
    purchase_date: str,
    country: str | None,
    total: float | None,
    currency: str | None,
    items: list[dict],
    policy: dict,
    result: dict,
    created_at: str,
    client_id: str,
) -> sqlite3.Row:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO receipts("
            "store, purchase_date, country, total, currency, items, policy, result, created_at, client_id"
            ") VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                store,
                purchase_date,
                country,
                total,
                currency,
                json.dumps(items),
                json.dumps(policy),
                json.dumps(result),
                created_at,
                client_id,
            ),
        )
        return conn.execute("SELECT * FROM receipts WHERE id=?", (cursor.lastrowid,)).fetchone()


def get_by_id_for_client(receipt_id: int, client_id: str) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM receipts WHERE id=? AND client_id=?",
            (receipt_id, client_id),
        ).fetchone()


def list_by_client(client_id: str) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM receipts WHERE client_id=?", (client_id,)).fetchall()


def update_policy_and_result(receipt_id: int, policy: dict, result: dict) -> sqlite3.Row:
    with get_connection() as conn:
        conn.execute(
            "UPDATE receipts SET policy=?, result=? WHERE id=?",
            (json.dumps(policy), json.dumps(result), receipt_id),
        )
        return conn.execute("SELECT * FROM receipts WHERE id=?", (receipt_id,)).fetchone()


def delete_for_client(receipt_id: int, client_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM receipts WHERE id=? AND client_id=?", (receipt_id, client_id))


def delete_all_for_client(client_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM receipts WHERE client_id=?", (client_id,))
