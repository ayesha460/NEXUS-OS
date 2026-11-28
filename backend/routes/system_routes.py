"""System information routes."""

from __future__ import annotations

from flask import Blueprint, jsonify

from backend.services.monitoring_service import get_system_info
from backend.utils.security import login_required

system_bp = Blueprint("system", __name__)


@system_bp.get("/api/system/info")
@login_required
def system_info():
    return jsonify(get_system_info())
