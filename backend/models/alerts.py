"""System alerts and activity audit log persistence."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.models.database import get_connection


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_alert(
    severity: str,
    category: str,
    metric: str,
    value: float,
    threshold_or_zscore: float,
    title: str,
    explanation: str,
    recommendation: str,
    timestamp: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    ts = timestamp or _utc_now_iso()
    with get_connection(db_path) as conn:
        # Avoid spamming identical unacknowledged alerts within the latest 5 entries
        recent = conn.execute(
            """
            SELECT id FROM system_alerts
            WHERE metric = ? AND category = ? AND acknowledged = 0
            ORDER BY timestamp DESC LIMIT 1
            """,
            (metric, category),
        ).fetchone()
        if recent is not None:
            conn.execute(
                """
                UPDATE system_alerts
                SET timestamp = ?, severity = ?, value = ?, threshold_or_zscore = ?,
                    title = ?, explanation = ?, recommendation = ?
                WHERE id = ?
                """,
                (
                    ts,
                    severity,
                    float(value),
                    float(threshold_or_zscore),
                    title,
                    explanation,
                    recommendation,
                    recent["id"],
                ),
            )
            return int(recent["id"])

        cursor = conn.execute(
            """
            INSERT INTO system_alerts (
                timestamp, severity, category, metric, value,
                threshold_or_zscore, title, explanation, recommendation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                severity,
                category,
                metric,
                float(value),
                float(threshold_or_zscore),
                title,
                explanation,
                recommendation,
            ),
        )
        return int(cursor.lastrowid)


def list_alerts(
    limit: int = 50,
    include_acknowledged: bool = True,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        if include_acknowledged:
            rows = conn.execute(
                "SELECT * FROM system_alerts ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM system_alerts
                WHERE acknowledged = 0
                ORDER BY timestamp DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]


def acknowledge_alert(
    alert_id: int, user_id: int, db_path: Path | str | None = None
) -> bool:
    with get_connection(db_path) as conn:
        res = conn.execute(
            """
            UPDATE system_alerts
            SET acknowledged = 1, acknowledged_by = ?
            WHERE id = ?
            """,
            (user_id, alert_id),
        )
        return res.rowcount > 0


def log_activity(
    action: str,
    user_id: int | None = None,
    username: str | None = None,
    target: str | None = None,
    status: str = "success",
    details: str | None = None,
    ip_address: str | None = None,
    db_path: Path | str | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO activity_logs (
                user_id, username, action, target, status, details, ip_address, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                username,
                action,
                target,
                status,
                details,
                ip_address,
                _utc_now_iso(),
            ),
        )


def list_activity_logs(
    limit: int = 50, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM activity_logs ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
