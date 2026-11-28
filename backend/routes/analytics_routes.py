"""Performance Analytics historical SQLite query & CSV export routes."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from backend.services.analytics_service import (
    export_history_csv,
    get_analytics_history,
    get_analytics_summary,
)
from backend.utils.helpers import api_error
from backend.utils.security import login_required

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/api/analytics/history")
@login_required
def analytics_history():
    range_key = request.args.get("range", "1h")
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        return jsonify(get_analytics_history(range_key=range_key, start=start, end=end))
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_RANGE")


@analytics_bp.get("/api/analytics/summary")
@login_required
def analytics_summary():
    range_key = request.args.get("range", "24h")
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        return jsonify(get_analytics_summary(range_key=range_key, start=start, end=end))
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_RANGE")


@analytics_bp.get("/api/analytics/export")
@login_required
def analytics_export():
    range_key = request.args.get("range", "24h")
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        csv_text = export_history_csv(range_key=range_key, start=start, end=end)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=nexus_os_performance_history.csv"
            },
        )
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_RANGE")
