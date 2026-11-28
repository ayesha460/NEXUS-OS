"""Intelligent System Insights & alert acknowledgment routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, session

from backend.models.alerts import acknowledge_alert
from backend.models.settings import get_user_settings
from backend.services.insights_service import get_insights_report
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required

insights_bp = Blueprint("insights", __name__)


@insights_bp.get("/api/insights")
@login_required
def insights():
    user_id = int(session["user_id"])
    settings = get_user_settings(user_id)
    report = get_insights_report(
        cpu_threshold=float(settings["cpu_threshold"]),
        memory_threshold=float(settings["memory_threshold"]),
        disk_threshold=float(settings["disk_threshold"]),
    )
    return jsonify(report)


@insights_bp.post("/api/insights/alerts/<int:alert_id>/acknowledge")
@login_required
@csrf_protect
def ack_alert(alert_id: int):
    user_id = int(session["user_id"])
    if not acknowledge_alert(alert_id, user_id):
        return api_error("Alert not found.", 404, "NOT_FOUND")
    return jsonify({"acknowledged": True, "alert_id": alert_id})
