"""Settings, profile, password, and audit log routes."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, current_app, jsonify, request, session

from backend.models.alerts import list_activity_logs, log_activity
from backend.models.metrics import prune_old_metrics
from backend.models.settings import get_user_settings, update_user_settings
from backend.models.user import (
    get_user_by_id,
    update_user_password,
    update_user_profile,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required
from backend.utils.validators import EMAIL_RE

settings_bp = Blueprint("settings", __name__)


@settings_bp.get("/api/settings")
@login_required
def get_settings():
    user_id = int(session["user_id"])
    user = get_user_by_id(user_id)
    settings = get_user_settings(user_id)
    logs = list_activity_logs(limit=25)
    return jsonify({
        "user": user,
        "settings": settings,
        "activity_logs": logs,
        "app_info": {
            "name": "NEXUS OS 2.0",
            "version": "2.0.0",
            "sampler_interval_sec": current_app.config["METRICS_SAMPLE_INTERVAL_SEC"],
        },
    })


@settings_bp.put("/api/settings")
@login_required
@csrf_protect
def save_settings():
    user_id = int(session["user_id"])
    data = request.get_json(silent=True) or {}
    try:
        theme = str(data.get("theme", "clean-light"))
        if theme not in ("clean-light", "warm-paper", "soft-slate"):
            raise ValueError("Invalid theme option.")

        refresh_sec = int(data.get("refresh_interval_sec", 2))
        if refresh_sec < 2 or refresh_sec > 60:
            raise ValueError("Refresh interval must be between 2 and 60 seconds.")

        cpu_t = float(data.get("cpu_threshold", 85))
        mem_t = float(data.get("memory_threshold", 85))
        disk_t = float(data.get("disk_threshold", 90))
        for label, val in [("CPU", cpu_t), ("Memory", mem_t), ("Disk", disk_t)]:
            if val < 10 or val > 100:
                raise ValueError(f"{label} threshold must be between 10 and 100%.")

        retention = int(data.get("retention_days", 7))
        if retention < 1 or retention > 365:
            raise ValueError("Retention days must be between 1 and 365.")

        timeout_min = int(data.get("session_timeout_min", 60))
        if timeout_min < 5 or timeout_min > 1440:
            raise ValueError("Session timeout must be between 5 and 1440 minutes.")

        updated = update_user_settings(
            user_id,
            {
                "theme": theme,
                "refresh_interval_sec": refresh_sec,
                "cpu_threshold": cpu_t,
                "memory_threshold": mem_t,
                "disk_threshold": disk_t,
                "retention_days": retention,
                "session_timeout_min": timeout_min,
            },
        )
        session["session_timeout_min"] = timeout_min
        prune_old_metrics(retention)
        log_activity(
            action="settings_update",
            user_id=user_id,
            username=session.get("username"),
            ip_address=request.remote_addr,
        )
        return jsonify({"settings": updated, "message": "Settings saved."})
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "SETTINGS_ERROR")


@settings_bp.put("/api/settings/profile")
@login_required
@csrf_protect
def save_profile():
    user_id = int(session["user_id"])
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip()
    if len(full_name) < 2 or len(full_name) > 80:
        return api_error("Full name must be 2-80 characters.", 400, "VALIDATION_ERROR")
    if not EMAIL_RE.match(email):
        return api_error("Valid email address is required.", 400, "VALIDATION_ERROR")
    try:
        user = update_user_profile(user_id, full_name=full_name, email=email)
    except sqlite3.IntegrityError:
        return api_error("Email is already in use by another account.", 409, "DUPLICATE_EMAIL")
    log_activity(
        action="profile_update",
        user_id=user_id,
        username=session.get("username"),
        ip_address=request.remote_addr,
    )
    return jsonify({"user": user, "message": "Profile updated."})


@settings_bp.put("/api/settings/password")
@login_required
@csrf_protect
def change_password():
    user_id = int(session["user_id"])
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get("current_password", ""))
    new_pw = str(data.get("new_password", ""))
    if len(new_pw) < 8 or not any(c.isalpha() for c in new_pw) or not any(c.isdigit() for c in new_pw):
        return api_error(
            "New password must be at least 8 characters with at least one letter and one number.",
            400,
            "VALIDATION_ERROR",
        )
    if not update_user_password(user_id, current_pw, new_pw):
        return api_error("Current password is incorrect.", 401, "INVALID_PASSWORD")
    log_activity(
        action="password_change",
        user_id=user_id,
        username=session.get("username"),
        ip_address=request.remote_addr,
    )
    return jsonify({"message": "Password updated successfully."})
