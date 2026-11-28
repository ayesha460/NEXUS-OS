"""Performance analytics service using historical SQLite metric records."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.models.metrics import query_metrics_range


def _parse_range(
    range_key: str | None, start_str: str | None, end_str: str | None
) -> tuple[str, str, str]:
    now = datetime.now(timezone.utc)
    if range_key == "custom" and start_str and end_str:
        start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=timezone.utc)
        if end_dt.tzinfo is None:
            end_dt = end_dt.replace(tzinfo=timezone.utc)
        if end_dt < start_dt:
            raise ValueError("End timestamp must be after start timestamp.")
        return start_dt.isoformat(), end_dt.isoformat(), "custom"

    mapping = {
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
    }
    key = (range_key or "1h").lower()
    delta = mapping.get(key, timedelta(hours=1))
    return (now - delta).isoformat(), now.isoformat(), key if key in mapping else "1h"


def _stat_block(values: list[float]) -> dict[str, float]:
    if not values:
        return {"avg": 0.0, "min": 0.0, "max": 0.0}
    return {
        "avg": round(sum(values) / len(values), 2),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
    }


def _aggregate_buckets(
    rows: list[dict[str, Any]], bucket_mode: str
) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        ts = row["timestamp"]
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        key = (
            dt.strftime("%Y-%m-%d %H:00")
            if bucket_mode == "hourly"
            else dt.strftime("%Y-%m-%d")
        )
        buckets[key].append(row)

    result: list[dict[str, Any]] = []
    for label in sorted(buckets.keys()):
        group = buckets[label]
        result.append({
            "bucket": label,
            "samples": len(group),
            "cpu_avg": round(sum(r["cpu_percent"] for r in group) / len(group), 2),
            "cpu_peak": round(max(r["cpu_percent"] for r in group), 2),
            "memory_avg": round(sum(r["memory_percent"] for r in group) / len(group), 2),
            "memory_peak": round(max(r["memory_percent"] for r in group), 2),
            "disk_avg": round(sum(r["disk_percent"] for r in group) / len(group), 2),
            "net_sent_avg_kbps": round(
                sum(r["net_sent_kbps"] for r in group) / len(group), 2
            ),
            "net_recv_avg_kbps": round(
                sum(r["net_recv_kbps"] for r in group) / len(group), 2
            ),
        })
    return result


def get_analytics_history(
    range_key: str | None = "1h",
    start: str | None = None,
    end: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    start_iso, end_iso, resolved_key = _parse_range(range_key, start, end)
    rows = query_metrics_range(start_iso, end_iso, limit=2000, db_path=db_path)

    return {
        "range": resolved_key,
        "start": start_iso,
        "end": end_iso,
        "sample_count": len(rows),
        "samples": rows,
        "hourly": _aggregate_buckets(rows, "hourly"),
        "daily": _aggregate_buckets(rows, "daily"),
    }


def get_analytics_summary(
    range_key: str | None = "24h",
    start: str | None = None,
    end: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    start_iso, end_iso, resolved_key = _parse_range(range_key, start, end)
    rows = query_metrics_range(start_iso, end_iso, limit=5000, db_path=db_path)

    cpus = [float(r["cpu_percent"]) for r in rows]
    mems = [float(r["memory_percent"]) for r in rows]
    disks = [float(r["disk_percent"]) for r in rows]
    net_up = [float(r["net_sent_kbps"]) for r in rows]
    net_down = [float(r["net_recv_kbps"]) for r in rows]

    cpu_trend = "stable"
    if len(cpus) >= 6:
        first_half = sum(cpus[: len(cpus) // 2]) / (len(cpus) // 2)
        second_half = sum(cpus[len(cpus) // 2 :]) / (len(cpus) - len(cpus) // 2)
        diff = second_half - first_half
        if diff > 5.0:
            cpu_trend = "rising"
        elif diff < -5.0:
            cpu_trend = "falling"

    return {
        "range": resolved_key,
        "start": start_iso,
        "end": end_iso,
        "sample_count": len(rows),
        "cpu": _stat_block(cpus),
        "memory": _stat_block(mems),
        "disk": _stat_block(disks),
        "network_upload_kbps": _stat_block(net_up),
        "network_download_kbps": _stat_block(net_down),
        "cpu_trend": cpu_trend,
    }


def export_history_csv(
    range_key: str | None = "24h",
    start: str | None = None,
    end: str | None = None,
    db_path: Path | str | None = None,
) -> str:
    start_iso, end_iso, _ = _parse_range(range_key, start, end)
    rows = query_metrics_range(start_iso, end_iso, limit=10000, db_path=db_path)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "timestamp",
        "cpu_percent",
        "memory_percent",
        "memory_used_gb",
        "memory_total_gb",
        "disk_percent",
        "disk_used_gb",
        "disk_total_gb",
        "net_sent_kbps",
        "net_recv_kbps",
        "process_count",
    ])
    for r in rows:
        writer.writerow([
            r["timestamp"],
            r["cpu_percent"],
            r["memory_percent"],
            r["memory_used_gb"],
            r["memory_total_gb"],
            r["disk_percent"],
            r["disk_used_gb"],
            r["disk_total_gb"],
            r["net_sent_kbps"],
            r["net_recv_kbps"],
            r["process_count"],
        ])
    return output.getvalue()
