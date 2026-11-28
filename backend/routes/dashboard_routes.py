"""Dashboard overview, health check, and HTML page serving routes."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, redirect, send_from_directory, session, url_for

from backend.models.alerts import list_alerts
from backend.models.metrics import get_recent_metrics
from backend.models.settings import get_user_settings
from backend.services.monitoring_service import collect_snapshot
from backend.services.process_service import list_processes
from backend.utils.helpers import utc_now_iso
from backend.utils.security import check_session_freshness, login_required

dashboard_bp = Blueprint("dashboard", __name__)

PAGE_MAP = {
    "dashboard": "dashboard.html",
    "monitoring": "monitoring.html",
    "processes": "processes.html",
    "scheduling": "scheduling.html",
    "memory": "memory.html",
    "deadlock": "deadlock.html",
    "filesystem": "filesystem.html",
    "analytics": "analytics.html",
    "insights": "insights.html",
    "system": "system.html",
    "reports": "reports.html",
    "settings": "settings.html",
}


@dashboard_bp.get("/")
def landing_page():
    return send_from_directory(current_app.config["FRONTEND_DIR"], "index.html")


@dashboard_bp.get("/login")
def login_page():
    if check_session_freshness():
        return redirect(url_for("dashboard.app_page", page_name="dashboard"))
    return send_from_directory(current_app.config["FRONTEND_DIR"], "login.html")


@dashboard_bp.get("/register")
def register_page():
    if check_session_freshness():
        return redirect(url_for("dashboard.app_page", page_name="dashboard"))
    return send_from_directory(current_app.config["FRONTEND_DIR"], "register.html")


@dashboard_bp.get("/app")
@login_required
def app_root():
    return redirect(url_for("dashboard.app_page", page_name="dashboard"))


@dashboard_bp.get("/app/<page_name>")
@login_required
def app_page(page_name: str):
    filename = PAGE_MAP.get(page_name)
    if not filename:
        return jsonify({"error": "Page not found"}), 404
    return send_from_directory(
        current_app.config["FRONTEND_DIR"] / "pages", filename
    )


@dashboard_bp.get("/css/<path:filename>")
def serve_css(filename: str):
    return send_from_directory(current_app.config["FRONTEND_DIR"] / "css", filename)


@dashboard_bp.get("/js/<path:filename>")
def serve_js(filename: str):
    return send_from_directory(current_app.config["FRONTEND_DIR"] / "js", filename)


@dashboard_bp.get("/api/health")
def health():
    return jsonify({
        "project": "NEXUS OS 2.0",
        "status": "online",
        "version": "2.0.0",
        "timestamp": utc_now_iso(),
    })


@dashboard_bp.get("/api/system/overview")
@login_required
def system_overview():
    snap = collect_snapshot()
    procs = list_processes(sort_by="cpu", limit=20)
    history = get_recent_metrics(limit=24)
    alerts = list_alerts(limit=8, include_acknowledged=False)

    user_id = int(session["user_id"])
    user_settings = get_user_settings(user_id)
    cpu_t = float(user_settings["cpu_threshold"])
    mem_t = float(user_settings["memory_threshold"])
    disk_t = float(user_settings["disk_threshold"])

    cpu_pct = snap["cpu"]["usage_percent"]
    mem_pct = snap["memory"]["usage_percent"]
    disk_pct = snap["disk"]["usage_percent"]

    if cpu_pct >= cpu_t + 10 or mem_pct >= mem_t + 10 or disk_pct >= disk_t + 5:
        health_status = "critical"
    elif cpu_pct >= cpu_t or mem_pct >= mem_t or disk_pct >= disk_t:
        health_status = "warning"
    else:
        health_status = "healthy"

    return jsonify({
        "snapshot": snap,
        "health_status": health_status,
        "thresholds": {
            "cpu": cpu_t,
            "memory": mem_t,
            "disk": disk_t,
        },
        "top_cpu_processes": procs["top_cpu"],
        "top_memory_processes": procs["top_memory"],
        "process_summary": procs["summary"],
        "recent_alerts": alerts,
        "history": history,
    })
