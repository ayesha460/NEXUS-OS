"""Explainable system insights: deterministic threshold checks vs statistical Z-score anomaly detection."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from backend.models.alerts import create_alert, list_alerts
from backend.models.metrics import get_recent_metrics
from backend.utils.helpers import utc_now_iso


def compute_zscore_analysis(
    values: list[float], latest_value: float, metric_label: str
) -> dict[str, Any]:
    """Compute moving average, sample std dev, and Z-score for explainable anomaly detection."""
    n = len(values)
    if n < 8:
        return {
            "metric": metric_label,
            "sufficient_baseline": False,
            "sample_count": n,
            "mean": round(sum(values) / n, 2) if n else latest_value,
            "std_dev": 0.0,
            "z_score": 0.0,
            "is_anomaly": False,
            "severity": "normal",
            "explanation": f"Collecting baseline samples ({n}/8 required) before statistical Z-score evaluation.",
        }

    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / max(1, n - 1)
    std_dev = math.sqrt(variance)

    if std_dev < 0.5:
        return {
            "metric": metric_label,
            "sufficient_baseline": True,
            "sample_count": n,
            "mean": round(mean, 2),
            "std_dev": round(std_dev, 2),
            "z_score": 0.0,
            "is_anomaly": False,
            "severity": "normal",
            "explanation": f"{metric_label} has remained stable around {mean:.1f}% (std dev {std_dev:.2f}%).",
        }

    z_score = (latest_value - mean) / std_dev
    abs_z = abs(z_score)
    is_anomaly = z_score >= 2.0
    severity = (
        "critical" if z_score >= 3.0 else ("warning" if z_score >= 2.0 else "normal")
    )

    if is_anomaly:
        explanation = (
            f"{metric_label} ({latest_value:.1f}%) is {z_score:.2f} standard deviations above "
            f"its recent moving average ({mean:.1f}% ± {std_dev:.1f}%)."
        )
    else:
        explanation = (
            f"{metric_label} ({latest_value:.1f}%) is within expected statistical range "
            f"(mean {mean:.1f}%, std dev {std_dev:.1f}%, z={abs_z:.2f})."
        )

    return {
        "metric": metric_label,
        "sufficient_baseline": True,
        "sample_count": n,
        "mean": round(mean, 2),
        "std_dev": round(std_dev, 2),
        "z_score": round(z_score, 2),
        "is_anomaly": is_anomaly,
        "severity": severity,
        "explanation": explanation,
    }


def evaluate_and_record_alerts(
    latest_sample: dict[str, Any],
    cpu_threshold: float = 85.0,
    memory_threshold: float = 85.0,
    disk_threshold: float = 90.0,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Evaluate threshold alerts and statistical anomalies on real historical readings."""
    history = get_recent_metrics(limit=40, db_path=db_path)
    ts = latest_sample.get("timestamp") or utc_now_iso()

    cpu_val = float(latest_sample["cpu_percent"])
    mem_val = float(latest_sample["memory_percent"])
    disk_val = float(latest_sample["disk_percent"])

    # 1. Deterministic Threshold Checks
    threshold_findings: list[dict[str, Any]] = []
    checks = [
        (
            "cpu",
            cpu_val,
            cpu_threshold,
            "High CPU Utilization",
            "Review the top CPU-consuming processes in Process Manager and terminate or nice runaway workloads.",
        ),
        (
            "memory",
            mem_val,
            memory_threshold,
            "High Memory Utilization",
            "Inspect top memory-consuming processes or close unused applications to prevent swap thrashing.",
        ),
        (
            "disk",
            disk_val,
            disk_threshold,
            "High Disk Utilization",
            "Free disk space or archive large logs/datasets; review sandbox and root mount usage.",
        ),
    ]

    for metric, val, thresh, title, rec in checks:
        if val >= thresh:
            sev = "critical" if val >= min(98.0, thresh + 10.0) else "warning"
            explanation = (
                f"{metric.upper()} utilization reached {val:.1f}%, exceeding the configured "
                f"threshold of {thresh:.1f}%."
            )
            create_alert(
                severity=sev,
                category="threshold",
                metric=metric,
                value=val,
                threshold_or_zscore=thresh,
                title=title,
                explanation=explanation,
                recommendation=rec,
                timestamp=ts,
                db_path=db_path,
            )
            threshold_findings.append({
                "category": "threshold",
                "severity": sev,
                "metric": metric,
                "value": val,
                "threshold": thresh,
                "title": title,
                "explanation": explanation,
                "recommendation": rec,
                "detected_at": ts,
            })

    # Sustained high CPU check (last 5 readings >= threshold - 10)
    if len(history) >= 5:
        last5_cpu = [float(r["cpu_percent"]) for r in history[-5:]]
        sustained_floor = max(60.0, cpu_threshold - 10.0)
        if all(v >= sustained_floor for v in last5_cpu):
            avg5 = round(sum(last5_cpu) / 5.0, 1)
            msg = (
                f"CPU usage has remained elevated (avg {avg5}% across last 5 samples, "
                f"above {sustained_floor:.0f}%)."
            )
            threshold_findings.append({
                "category": "threshold",
                "severity": "warning",
                "metric": "cpu_sustained",
                "value": avg5,
                "threshold": sustained_floor,
                "title": "Sustained Elevated CPU Load",
                "explanation": msg,
                "recommendation": "Investigate persistent background tasks or CPU-bound jobs in Process Manager.",
                "detected_at": ts,
            })

    # 2. Statistical Anomaly Detection (Moving Average + Std Dev + Z-score)
    # Exclude the newest point if already stored so baseline is prior samples
    baseline_rows = history[:-1] if len(history) > 1 else history
    cpu_baseline = [float(r["cpu_percent"]) for r in baseline_rows]
    mem_baseline = [float(r["memory_percent"]) for r in baseline_rows]

    cpu_stat = compute_zscore_analysis(cpu_baseline, cpu_val, "CPU")
    mem_stat = compute_zscore_analysis(mem_baseline, mem_val, "Memory")

    anomaly_findings: list[dict[str, Any]] = []
    for stat_obj, metric_key, rec in [
        (
            cpu_stat,
            "cpu",
            "Anomalous CPU spike detected relative to recent baseline. Check recently started processes.",
        ),
        (
            mem_stat,
            "memory",
            "Memory utilization is unusually high compared with recent readings. Check for memory leaks or large allocations.",
        ),
    ]:
        if stat_obj["is_anomaly"]:
            create_alert(
                severity=stat_obj["severity"],
                category="anomaly",
                metric=metric_key,
                value=cpu_val if metric_key == "cpu" else mem_val,
                threshold_or_zscore=stat_obj["z_score"],
                title=f"Statistical {stat_obj['metric']} Spike (Z={stat_obj['z_score']})",
                explanation=stat_obj["explanation"],
                recommendation=rec,
                timestamp=ts,
                db_path=db_path,
            )
            anomaly_findings.append({
                "category": "anomaly",
                "severity": stat_obj["severity"],
                "metric": metric_key,
                "z_score": stat_obj["z_score"],
                "mean": stat_obj["mean"],
                "std_dev": stat_obj["std_dev"],
                "explanation": stat_obj["explanation"],
                "recommendation": rec,
                "detected_at": ts,
            })

    return {
        "threshold_alerts": threshold_findings,
        "statistical_anomalies": anomaly_findings,
        "statistical_baselines": {
            "cpu": cpu_stat,
            "memory": mem_stat,
        },
    }


def get_insights_report(
    cpu_threshold: float = 85.0,
    memory_threshold: float = 85.0,
    disk_threshold: float = 90.0,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    from backend.services.monitoring_service import collect_snapshot

    snap = collect_snapshot()
    live = evaluate_and_record_alerts(
        latest_sample={
            "timestamp": snap["timestamp"],
            "cpu_percent": snap["cpu"]["usage_percent"],
            "memory_percent": snap["memory"]["usage_percent"],
            "disk_percent": snap["disk"]["usage_percent"],
        },
        cpu_threshold=cpu_threshold,
        memory_threshold=memory_threshold,
        disk_threshold=disk_threshold,
        db_path=db_path,
    )
    recorded_alerts = list_alerts(limit=50, db_path=db_path)

    return {
        "generated_at": snap["timestamp"],
        "methodology": {
            "threshold_checks": (
                f"Deterministic rule evaluation against configured limits "
                f"(CPU >= {cpu_threshold}%, Memory >= {memory_threshold}%, Disk >= {disk_threshold}%)."
            ),
            "statistical_anomaly_detection": (
                "Rolling-window moving average (μ), sample standard deviation (σ), and Z-score "
                "z = (x - μ) / σ over recent SQLite telemetry samples. Flags z >= 2.0 (warning) "
                "and z >= 3.0 (critical) when baseline >= 8 samples and σ >= 0.5."
            ),
        },
        "current_readings": {
            "cpu_percent": snap["cpu"]["usage_percent"],
            "memory_percent": snap["memory"]["usage_percent"],
            "disk_percent": snap["disk"]["usage_percent"],
        },
        "live_evaluation": live,
        "alert_history": recorded_alerts,
    }
