"""
Lightweight SQLite-backed request/response logging for the gateway.
Requirement covered: "The gateway should maintain request and response logs."
"""

import sqlite3
import threading
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from gateway.config import DB_PATH

_lock = threading.Lock()


def _get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _lock:
        conn = _get_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                method TEXT NOT NULL,
                path TEXT NOT NULL,
                service TEXT,
                instance_url TEXT,
                status_code INTEGER NOT NULL,
                latency_ms REAL NOT NULL,
                client_key TEXT
            )
            """
        )
        conn.commit()
        conn.close()


def log_request(
    method: str,
    path: str,
    status_code: int,
    latency_ms: float,
    service: Optional[str] = None,
    instance_url: Optional[str] = None,
    client_key: Optional[str] = None,
):
    timestamp = datetime.now(timezone.utc).isoformat()
    with _lock:
        conn = _get_conn()
        conn.execute(
            """
            INSERT INTO request_logs
                (timestamp, method, path, service, instance_url, status_code, latency_ms, client_key)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (timestamp, method, path, service, instance_url, status_code, latency_ms, client_key),
        )
        conn.commit()
        conn.close()


def get_recent_logs(limit: int = 50) -> List[Dict[str, Any]]:
    with _lock:
        conn = _get_conn()
        rows = conn.execute(
            "SELECT * FROM request_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
    return [dict(row) for row in rows]
