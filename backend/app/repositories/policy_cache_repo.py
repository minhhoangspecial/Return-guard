"""Persistence queries for cached store return policies."""
import json
import sqlite3

from app.db.database import get_connection


def get_cached_policy(cache_key: str) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM policy_cache WHERE key=?", (cache_key,)).fetchone()


def upsert_cached_policy(cache_key: str, policy: dict, verified_at: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO policy_cache VALUES(?,?,?)",
            (cache_key, json.dumps(policy), verified_at),
        )
