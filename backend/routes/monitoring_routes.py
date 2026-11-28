"""Live Linux hardware & OS resource monitoring routes."""

from __future__ import annotations

from flask import Blueprint, jsonify

from backend.services.monitoring_service import (
    collect_snapshot,
    get_cpu_metrics,
    get_disk_metrics,
    get_memory_metrics,
    get_network_metrics,
)
from backend.utils.security import login_required

monitoring_bp = Blueprint("monitoring", __name__)


@monitoring_bp.get("/api/monitoring/cpu")
@login_required
def cpu_metrics():
    return jsonify(get_cpu_metrics())


@monitoring_bp.get("/api/monitoring/memory")
@login_required
def memory_metrics():
    return jsonify(get_memory_metrics())


@monitoring_bp.get("/api/monitoring/disk")
@login_required
def disk_metrics():
    return jsonify(get_disk_metrics())


@monitoring_bp.get("/api/monitoring/network")
@login_required
def network_metrics():
    return jsonify(get_network_metrics())


@monitoring_bp.get("/api/monitoring/all")
@login_required
def all_metrics():
    return jsonify(collect_snapshot())
