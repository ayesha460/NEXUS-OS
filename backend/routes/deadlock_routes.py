"""Deadlock Analyzer API routes (Banker's Safety & Resource Request)."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.services.deadlock_service import (
    run_bankers_safety,
    run_resource_request,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required

deadlock_bp = Blueprint("deadlock", __name__)


@deadlock_bp.post("/api/deadlock/safety")
@login_required
@csrf_protect
def deadlock_safety():
    data = request.get_json(silent=True) or {}
    try:
        available = data.get("available", [])
        allocation = data.get("allocation", [])
        maximum = data.get("maximum", [])
        return jsonify(run_bankers_safety(available, allocation, maximum))
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "DEADLOCK_INPUT_ERROR")


@deadlock_bp.post("/api/deadlock/request")
@login_required
@csrf_protect
def deadlock_request():
    data = request.get_json(silent=True) or {}
    try:
        process_index = int(data.get("process_index", 0))
        request_vec = data.get("request", [])
        available = data.get("available", [])
        allocation = data.get("allocation", [])
        maximum = data.get("maximum", [])
        return jsonify(
            run_resource_request(
                process_index=process_index,
                request_vec=request_vec,
                available=available,
                allocation=allocation,
                maximum=maximum,
            )
        )
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "DEADLOCK_REQUEST_ERROR")
