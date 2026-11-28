"""Process management API routes with strict permission and PID safeguards."""

from __future__ import annotations

from flask import Blueprint, jsonify, request, session

from backend.models.alerts import log_activity
from backend.services.process_service import (
    get_process_detail,
    list_processes,
    terminate_process,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required
from backend.utils.validators import parse_positive_int

process_bp = Blueprint("process", __name__)


@process_bp.get("/api/processes")
@login_required
def get_processes():
    search = request.args.get("search", "")
    status = request.args.get("status", "")
    sort_by = request.args.get("sort", "cpu")
    order = request.args.get("order", "desc")
    try:
        limit = parse_positive_int(
            request.args.get("limit", 100), "limit", minimum=1, maximum=500
        )
    except ValueError as exc:
        return api_error(str(exc), 400, "VALIDATION_ERROR")

    return jsonify(
        list_processes(
            search=search,
            status_filter=status,
            sort_by=sort_by,
            order=order,
            limit=limit,
        )
    )


@process_bp.get("/api/processes/<int:pid>")
@login_required
def process_detail(pid: int):
    try:
        return jsonify(get_process_detail(pid))
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_PID")
    except LookupError as exc:
        return api_error(str(exc), 404, "PROCESS_NOT_FOUND")
    except PermissionError as exc:
        return api_error(str(exc), 403, "ACCESS_DENIED")


@process_bp.post("/api/processes/<int:pid>/terminate")
@login_required
@csrf_protect
def terminate(pid: int):
    data = request.get_json(silent=True) or {}
    if data.get("confirmed") is not True:
        return api_error(
            "Explicit termination confirmation is required.",
            400,
            "CONFIRMATION_REQUIRED",
        )
    force = bool(data.get("force", False))

    try:
        result = terminate_process(pid, force=force)
        log_activity(
            action="process_terminate",
            user_id=session.get("user_id"),
            username=session.get("username"),
            target=f"PID {pid} ({result['name']})",
            status="success",
            details=result["signal"],
            ip_address=request.remote_addr,
        )
        return jsonify(result)
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_PID")
    except LookupError as exc:
        return api_error(str(exc), 404, "PROCESS_NOT_FOUND")
    except PermissionError as exc:
        log_activity(
            action="process_terminate",
            user_id=session.get("user_id"),
            username=session.get("username"),
            target=f"PID {pid}",
            status="denied",
            details=str(exc),
            ip_address=request.remote_addr,
        )
        return api_error(str(exc), 403, "PROTECTED_OR_DENIED")
