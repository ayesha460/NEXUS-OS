"""User settings persistence model."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.models.database import get_connection

DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "clean-light",
    "refresh_interval_sec": 2,
    "cpu_threshold": 85.0,
    "memory_threshold": 85.0,
    "disk_threshold": 90.0,
    "retention_days": 7,
    "session_timeout_min": 60,
}


def get_user_settings(
    user_id: int, db_path: Path | str | None = None
) -> dict[str, Any]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM user_settings WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row is None:
            now = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO user_settings (user_id, updated_at) VALUES (?, ?)",
                (user_id, now),
            )
            return {**DEFAULT_SETTINGS, "user_id": user_id, "updated_at": now}
        return dict(row)


def update_user_settings(
    user_id: int, payload: dict[str, Any], db_path: Path | str | None = None
) -> dict[str, Any]:
    current = get_user_settings(user_id, db_path=db_path)
    merged = {
        "theme": str(payload.get("theme", current["theme"])),
        "refresh_interval_sec": int(
            payload.get("refresh_interval_sec", current["refresh_interval_sec"])
        ),
        "cpu_threshold": float(
            payload.get("cpu_threshold", current["cpu_threshold"])
        ),
        "memory_threshold": float(
            payload.get("memory_threshold", current["memory_threshold"])
        ),
        "disk_threshold": float(
            payload.get("disk_threshold", current["disk_threshold"])
        ),
        "retention_days": int(
            payload.get("retention_days", current["retention_days"])
        ),
        "session_timeout_min": int(
            payload.get("session_timeout_min", current["session_timeout_min"])
        ),
    }
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE user_settings
            SET theme = ?, refresh_interval_sec = ?, cpu_threshold = ?,
                memory_threshold = ?, disk_threshold = ?, retention_days = ?,
                session_timeout_min = ?, updated_at = ?
            WHERE user_id = ?
            """,
            (
                merged["theme"],
                merged["refresh_interval_sec"],
                merged["cpu_threshold"],
                merged["memory_threshold"],
                merged["disk_threshold"],
                merged["retention_days"],
                merged["session_timeout_min"],
                now,
                user_id,
            ),
        )
    return {**merged, "user_id": user_id, "updated_at": now}
