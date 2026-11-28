"""CPU Scheduling Lab API routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.services.scheduling_service import (
    compare_scheduling_algorithms,
    run_scheduling_simulation,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required
from backend.utils.validators import parse_positive_int

scheduling_bp = Blueprint("scheduling", __name__)


def _parse_scheduling_payload(data: dict) -> tuple[list[dict], int]:
    processes = data.get("processes")
    if not isinstance(processes, list) or not processes:
        raise ValueError("Provide a non-empty processes list.")
    if len(processes) > 30:
        raise ValueError("Maximum 30 processes allowed per simulation.")

    quantum = parse_positive_int(
        data.get("quantum", 2), "quantum", minimum=1, maximum=1000
    )
    return processes, quantum


@scheduling_bp.post("/api/scheduling/run")
@login_required
@csrf_protect
def run_schedule():
    data = request.get_json(silent=True) or {}
    algorithm = str(data.get("algorithm", "fcfs"))
    try:
        processes, quantum = _parse_scheduling_payload(data)
        result = run_scheduling_simulation(algorithm, processes, quantum=quantum)
        return jsonify(result)
    except (KeyError, TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "SCHEDULING_ERROR")


@scheduling_bp.post("/api/scheduling/compare")
@login_required
@csrf_protect
def compare_schedules():
    data = request.get_json(silent=True) or {}
    try:
        processes, quantum = _parse_scheduling_payload(data)
        result = compare_scheduling_algorithms(processes, quantum=quantum)
        return jsonify(result)
    except (KeyError, TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "SCHEDULING_ERROR")
