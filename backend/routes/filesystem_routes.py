"""Sandboxed File System Explorer API routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, session

from backend.models.alerts import log_activity
from backend.services.filesystem_service import (
    create_entry,
    delete_entry,
    list_directory,
    read_file_preview,
    rename_entry,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required

filesystem_bp = Blueprint("filesystem", __name__)


def _sandbox_root() -> Path:
    return Path(current_app.config["SANDBOX_DIR"])


@filesystem_bp.get("/api/files")
@login_required
def list_files():
    rel_path = request.args.get("path", "")
    search = request.args.get("search", "")
    try:
        return jsonify(list_directory(_sandbox_root(), rel_path=rel_path, search=search))
    except PermissionError as exc:
        return api_error(str(exc), 403, "SANDBOX_VIOLATION")
    except (FileNotFoundError, NotADirectoryError) as exc:
        return api_error(str(exc), 404, "NOT_FOUND")
    except ValueError as exc:
        return api_error(str(exc), 400, "INVALID_PATH")


@filesystem_bp.get("/api/files/preview")
@login_required
def preview_file():
    rel_path = request.args.get("path", "")
    try:
        return jsonify(read_file_preview(_sandbox_root(), rel_path=rel_path))
    except PermissionError as exc:
        return api_error(str(exc), 403, "SANDBOX_VIOLATION")
    except FileNotFoundError as exc:
        return api_error(str(exc), 404, "NOT_FOUND")
    except ValueError as exc:
        return api_error(str(exc), 400, "PREVIEW_ERROR")


@filesystem_bp.post("/api/files")
@login_required
@csrf_protect
def create_file_or_folder():
    data = request.get_json(silent=True) or {}
    parent_path = str(data.get("path", ""))
    name = str(data.get("name", ""))
    entry_type = str(data.get("type", "file"))
    content = str(data.get("content", ""))

    try:
        entry = create_entry(
            _sandbox_root(),
            parent_path=parent_path,
            name=name,
            entry_type=entry_type,
            content=content,
        )
        log_activity(
            action="fs_create",
            user_id=session.get("user_id"),
            username=session.get("username"),
            target=entry["path"],
            details=entry["type"],
            ip_address=request.remote_addr,
        )
        return jsonify(entry), 201
    except PermissionError as exc:
        return api_error(str(exc), 403, "SANDBOX_VIOLATION")
    except FileNotFoundError as exc:
        return api_error(str(exc), 404, "NOT_FOUND")
    except FileExistsError as exc:
        return api_error(str(exc), 409, "ALREADY_EXISTS")
    except ValueError as exc:
        return api_error(str(exc), 400, "VALIDATION_ERROR")


@filesystem_bp.patch("/api/files")
@login_required
@csrf_protect
def rename_file_or_folder():
    data = request.get_json(silent=True) or {}
    rel_path = str(data.get("path", ""))
    new_name = str(data.get("new_name", ""))
    try:
        entry = rename_entry(_sandbox_root(), rel_path=rel_path, new_name=new_name)
        log_activity(
            action="fs_rename",
            user_id=session.get("user_id"),
            username=session.get("username"),
            target=f"{rel_path} -> {entry['path']}",
            ip_address=request.remote_addr,
        )
        return jsonify(entry)
    except PermissionError as exc:
        return api_error(str(exc), 403, "SANDBOX_VIOLATION")
    except FileNotFoundError as exc:
        return api_error(str(exc), 404, "NOT_FOUND")
    except FileExistsError as exc:
        return api_error(str(exc), 409, "ALREADY_EXISTS")
    except ValueError as exc:
        return api_error(str(exc), 400, "VALIDATION_ERROR")


@filesystem_bp.delete("/api/files")
@login_required
@csrf_protect
def delete_file_or_folder():
    data = request.get_json(silent=True) or {}
    rel_path = str(data.get("path") or request.args.get("path") or "")
    if data.get("confirmed") is not True:
        return api_error(
            "Explicit deletion confirmation is required.",
            400,
            "CONFIRMATION_REQUIRED",
        )
    try:
        result = delete_entry(_sandbox_root(), rel_path=rel_path)
        log_activity(
            action="fs_delete",
            user_id=session.get("user_id"),
            username=session.get("username"),
            target=rel_path,
            ip_address=request.remote_addr,
        )
        return jsonify(result)
    except PermissionError as exc:
        return api_error(str(exc), 403, "SANDBOX_VIOLATION")
    except FileNotFoundError as exc:
        return api_error(str(exc), 404, "NOT_FOUND")
    except ValueError as exc:
        return api_error(str(exc), 400, "VALIDATION_ERROR")
