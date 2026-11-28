"""System metrics and process snapshot persistence helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.models.database import get_connection


def insert_metric_sample(
    sample: dict[str, Any], db_path: Path | str | None = None
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO system_metrics (
                timestamp, cpu_percent, memory_percent, memory_used_gb,
                memory_total_gb, disk_percent, disk_used_gb, disk_total_gb,
                net_sent_kbps, net_recv_kbps, net_bytes_sent, net_bytes_recv,
                process_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sample["timestamp"],
                float(sample["cpu_percent"]),
                float(sample["memory_percent"]),
                float(sample["memory_used_gb"]),
                float(sample["memory_total_gb"]),
                float(sample["disk_percent"]),
                float(sample["disk_used_gb"]),
                float(sample["disk_total_gb"]),
                float(sample.get("net_sent_kbps", 0.0)),
                float(sample.get("net_recv_kbps", 0.0)),
                int(sample.get("net_bytes_sent", 0)),
                int(sample.get("net_bytes_recv", 0)),
                int(sample.get("process_count", 0)),
            ),
        )
        return int(cursor.lastrowid)


def insert_process_snapshots(
    timestamp: str,
    processes: list[dict[str, Any]],
    db_path: Path | str | None = None,
) -> None:
    if not processes:
        return
    rows = [
        (
            timestamp,
            int(p["pid"]),
            str(p.get("name") or "unknown"),
            str(p.get("username") or ""),
            float(p.get("cpu_percent") or 0.0),
            float(p.get("memory_percent") or 0.0),
            str(p.get("status") or ""),
        )
        for p in processes
    ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO process_snapshots (
                timestamp, pid, name, username, cpu_percent, memory_percent, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def query_metrics_range(
    start_iso: str,
    end_iso: str,
    limit: int = 1000,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM system_metrics
            WHERE timestamp >= ? AND timestamp <= ?
            ORDER BY timestamp ASC
            LIMIT ?
            """,
            (start_iso, end_iso, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_recent_metrics(
    limit: int = 60, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM system_metrics
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]


def prune_old_metrics(
    retention_days: int, db_path: Path | str | None = None
) -> dict[str, int]:
    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=max(1, retention_days))
    ).isoformat()
    with get_connection(db_path) as conn:
        m_del = conn.execute(
            "DELETE FROM system_metrics WHERE timestamp < ?", (cutoff,)
        ).rowcount
        p_del = conn.execute(
            "DELETE FROM process_snapshots WHERE timestamp < ?", (cutoff,)
        ).rowcount
        a_del = conn.execute(
            "DELETE FROM system_alerts WHERE timestamp < ? AND acknowledged = 1",
            (cutoff,),
        ).rowcount
        return {
            "metrics_deleted": int(m_del or 0),
            "snapshots_deleted": int(p_del or 0),
            "alerts_deleted": int(a_del or 0),
        }
