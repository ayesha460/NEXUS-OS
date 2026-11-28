"""Tests for SQLite persistence, Analytics, Z-Score Insights, Settings, and API validation."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.models.metrics import insert_metric_sample, prune_old_metrics
from backend.services.analytics_service import (
    export_history_csv,
    get_analytics_summary,
)
from backend.services.insights_service import compute_zscore_analysis


def test_database_metrics_analytics_and_retention(app, auth_client):
    client, token = auth_client
    db_path = app.config["DATABASE_PATH"]

    now = datetime.now(timezone.utc).isoformat()
    for cpu in (20.0, 22.0, 25.0, 21.0, 24.0, 23.0, 26.0, 22.0, 91.0):
        insert_metric_sample(
            {
                "timestamp": now,
                "cpu_percent": cpu,
                "memory_percent": 50.0,
                "memory_used_gb": 4.0,
                "memory_total_gb": 8.0,
                "disk_percent": 40.0,
                "disk_used_gb": 40.0,
                "disk_total_gb": 100.0,
                "net_sent_kbps": 12.5,
                "net_recv_kbps": 30.0,
                "process_count": 42,
            },
            db_path=db_path,
        )

    summary = get_analytics_summary("1h", db_path=db_path)
    assert summary["sample_count"] == 9
    assert summary["cpu"]["max"] == 91.0

    csv_text = export_history_csv("1h", db_path=db_path)
    assert "cpu_percent" in csv_text
    assert "91.0" in csv_text

    res_hist = client.get("/api/analytics/history?range=1h")
    assert res_hist.status_code == 200
    assert res_hist.get_json()["sample_count"] == 9

    res_insights = client.get("/api/insights")
    assert res_insights.status_code == 200
    assert "methodology" in res_insights.get_json()

    res_rep = client.get("/api/reports?type=health&format=json")
    assert res_rep.status_code == 200

    res_set = client.put(
        "/api/settings",
        headers={"X-CSRF-Token": token},
        json={
            "theme": "warm-paper",
            "refresh_interval_sec": 5,
            "cpu_threshold": 80,
            "memory_threshold": 80,
            "disk_threshold": 90,
            "retention_days": 14,
            "session_timeout_min": 45,
        },
    )
    assert res_set.status_code == 200
    assert res_set.get_json()["settings"]["theme"] == "warm-paper"

    pruned = prune_old_metrics(7, db_path=db_path)
    assert pruned["metrics_deleted"] == 0


def test_statistical_zscore_anomaly_detection():
    baseline = [20.0, 22.0, 19.0, 21.0, 23.0, 20.0, 21.0, 22.0, 18.0, 20.0]
    normal = compute_zscore_analysis(baseline, 21.5, "CPU")
    assert normal["is_anomaly"] is False

    spike = compute_zscore_analysis(baseline, 85.0, "CPU")
    assert spike["is_anomaly"] is True
    assert spike["severity"] == "critical"
    assert spike["z_score"] >= 3.0


def test_api_validation_errors(auth_client):
    client, token = auth_client
    assert (
        client.post(
            "/api/scheduling/run",
            headers={"X-CSRF-Token": token},
            json={"algorithm": "fcfs", "processes": []},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/deadlock/safety",
            headers={"X-CSRF-Token": token},
            json={"available": [1], "allocation": [[5]], "maximum": [[2]]},
        ).status_code
        == 400
    )
