"""Reports generation and CSV export routes."""

from __future__ import annotations

import csv
import io
from typing import Any

from flask import Blueprint, Response, jsonify, request, session

from backend.models.alerts import list_alerts
from backend.models.settings import get_user_settings
from backend.services.analytics_service import (
    export_history_csv,
    get_analytics_summary,
)
from backend.services.insights_service import get_insights_report
from backend.services.monitoring_service import collect_snapshot, get_system_info
from backend.services.process_service import list_processes
from backend.utils.helpers import api_error, utc_now_iso
from backend.utils.security import login_required

reports_bp = Blueprint("reports", __name__)


def _csv_response(rows: list[list[Any]], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.get("/api/reports")
@login_required
def get_report():
    report_type = request.args.get("type", "health").lower()
    fmt = request.args.get("format", "json").lower()
    range_key = request.args.get("range", "24h")
    user_id = int(session["user_id"])
    settings = get_user_settings(user_id)

    if report_type == "history":
        if fmt == "csv":
            return Response(
                export_history_csv(range_key=range_key),
                mimetype="text/csv",
                headers={
                    "Content-Disposition": "attachment; filename=nexus_history_report.csv"
                },
            )
        summary = get_analytics_summary(range_key=range_key)
        return jsonify({
            "report_type": "history",
            "title": "Performance History Report",
            "generated_at": utc_now_iso(),
            "summary": summary,
        })

    if report_type == "processes":
        proc_data = list_processes(sort_by="cpu", limit=50)
        if fmt == "csv":
            rows: list[list[Any]] = [
                ["PID", "Name", "Username", "CPU %", "Memory %", "Status", "Start Time"]
            ]
            for p in proc_data["processes"]:
                rows.append([
                    p["pid"],
                    p["name"],
                    p["username"],
                    p["cpu_percent"],
                    p["memory_percent"],
                    p["status"],
                    p["start_time"] or "",
                ])
            return _csv_response(rows, "nexus_process_summary.csv")
        return jsonify({
            "report_type": "processes",
            "title": "Process Summary Report",
            "generated_at": utc_now_iso(),
            "summary": proc_data["summary"],
            "top_cpu": proc_data["top_cpu"],
            "top_memory": proc_data["top_memory"],
            "processes": proc_data["processes"][:30],
        })

    if report_type == "resources":
        snap = collect_snapshot()
        sys_info = get_system_info()
        if fmt == "csv":
            rows = [
                ["Metric", "Value", "Details"],
                ["CPU Usage %", snap["cpu"]["usage_percent"], f"{snap['cpu']['logical_cores']} logical cores"],
                ["Memory Usage %", snap["memory"]["usage_percent"], f"{snap['memory']['used_gb']} / {snap['memory']['total_gb']} GB"],
                ["Swap Usage %", snap["memory"]["swap"]["usage_percent"], f"{snap['memory']['swap']['used_gb']} / {snap['memory']['swap']['total_gb']} GB"],
                ["Disk Usage %", snap["disk"]["usage_percent"], f"{snap['disk']['used_gb']} / {snap['disk']['total_gb']} GB"],
                ["Network Upload KB/s", snap["network"]["upload_kbps"], f"Total sent {snap['network']['sent_mb']} MB"],
                ["Network Download KB/s", snap["network"]["download_kbps"], f"Total recv {snap['network']['recv_mb']} MB"],
            ]
            return _csv_response(rows, "nexus_resource_utilization.csv")
        return jsonify({
            "report_type": "resources",
            "title": "Resource Utilization Report",
            "generated_at": utc_now_iso(),
            "snapshot": snap,
            "system_info": sys_info,
        })

    if report_type == "health":
        snap = collect_snapshot()
        sys_info = get_system_info()
        insights = get_insights_report(
            cpu_threshold=float(settings["cpu_threshold"]),
            memory_threshold=float(settings["memory_threshold"]),
            disk_threshold=float(settings["disk_threshold"]),
        )
        alerts = list_alerts(limit=20)
        if fmt == "csv":
            rows = [
                ["Timestamp", "Severity", "Category", "Metric", "Value", "Title", "Recommendation"]
            ]
            for a in alerts:
                rows.append([
                    a["timestamp"],
                    a["severity"],
                    a["category"],
                    a["metric"],
                    a["value"],
                    a["title"],
                    a["recommendation"],
                ])
            return _csv_response(rows, "nexus_system_health_report.csv")
        return jsonify({
            "report_type": "health",
            "title": "System Health & Diagnostic Report",
            "generated_at": utc_now_iso(),
            "snapshot": snap,
            "system_info": sys_info,
            "insights": insights,
            "alerts": alerts,
        })

    return api_error(
        "Unsupported report type. Use: health, resources, processes, history.",
        400,
        "INVALID_REPORT_TYPE",
    )
