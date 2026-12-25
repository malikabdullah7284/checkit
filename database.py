"""
database.py — SQLite storage for status-change history.

Every time a camera changes status (healthy -> covered,
covered -> healthy, ...) one row is saved with the time.
This history is the proof an owner sees: "Camera 3 was covered
from 2:15 PM to 3:40 PM."

SQLite is built into Python — no install, no server.
"""

import sqlite3
import threading

import config
from cameras import now_iso

_lock = threading.Lock()


def _connect(db_path=None):
    connection = sqlite3.connect(db_path or config.DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(db_path=None):
    """Create the history table if it does not exist yet."""
    with _lock:
        connection = _connect(db_path)
        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_id TEXT NOT NULL,
                    camera_name TEXT NOT NULL,
                    old_status TEXT,
                    new_status TEXT NOT NULL,
                    problem TEXT,
                    message TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()
        finally:
            connection.close()


def record_change(camera, old_status, db_path=None):
    """Save one status change for a camera."""
    with _lock:
        connection = _connect(db_path)
        try:
            connection.execute(
                """
                INSERT INTO status_history
                    (camera_id, camera_name, old_status, new_status,
                     problem, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    camera.id,
                    camera.name,
                    old_status,
                    camera.status,
                    camera.problem,
                    camera.message,
                    now_iso(),
                ),
            )
            connection.commit()
        finally:
            connection.close()


def get_history(limit=30, db_path=None):
    """Latest status changes, newest first, as a list of dicts."""
    with _lock:
        connection = _connect(db_path)
        try:
            rows = connection.execute(
                """
                SELECT id, camera_id, camera_name, old_status, new_status,
                       problem, message, created_at
                FROM status_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()
