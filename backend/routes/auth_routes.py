"""Authentication routes: login, register, logout, current user, CSRF token."""

from __future__ import annotations

import sqlite3
import time

from flask import Blueprint, jsonify, request, session

from backend.models.alerts import log_activity
from backend.models.settings import get_user_settings
from backend.models.user import (
    count_users,
    create_user,
    get_user_by_id,
    verify_user_credentials,
)
from backend.utils.helpers import api_error
from backend.utils.security import (
    check_session_freshness,
    csrf_protect,
    ensure_csrf_token,
    rate_limit,
)
from backend.utils.validators import validate_registration_payload

auth_bp = Blueprint("auth", __name__)


@auth_bp.get("/api/auth/csrf-token")
def get_csrf_token():
    token = ensure_csrf_token()
    return jsonify({"csrf_token": token, "users_exist": count_users() > 0})


@auth_bp.get("/api/auth/me")
def current_user():
    if not check_session_freshness():
        return jsonify({"authenticated": False, "user": None}), 401
    user = get_user_by_id(int(session["user_id"]))
    if not user:
        session.clear()
        return jsonify({"authenticated": False, "user": None}), 401
    settings = get_user_settings(user["id"])
    return jsonify({
        "authenticated": True,
        "user": user,
        "settings": settings,
        "csrf_token": ensure_csrf_token(),
    })


@auth_bp.post("/api/auth/register")
@rate_limit("register", max_requests=10, window_seconds=300)
@csrf_protect
def register():
    data = request.get_json(silent=True) or {}
    ok, err = validate_registration_payload(data)
    if not ok:
        return api_error(err, 400, "VALIDATION_ERROR")

    try:
        user = create_user(
            username=str(data["username"]),
            email=str(data["email"]),
            full_name=str(data["full_name"]),
            password=str(data["password"]),
        )
    except sqlite3.IntegrityError:
        return api_error(
            "Username or email address is already registered.",
            409,
            "DUPLICATE_ACCOUNT",
        )

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["last_active_ts"] = time.time()
    session["session_timeout_min"] = 60
    csrf_token = ensure_csrf_token()

    log_activity(
        action="user_register",
        user_id=user["id"],
        username=user["username"],
        target=user["username"],
        ip_address=request.remote_addr,
    )
    return (
        jsonify({
            "message": "Account created successfully.",
            "user": user,
            "csrf_token": csrf_token,
        }),
        201,
    )


@auth_bp.post("/api/auth/login")
@rate_limit("login")
@csrf_protect
def login():
    data = request.get_json(silent=True) or {}
    identifier = str(data.get("identifier") or data.get("username") or "").strip()
    password = str(data.get("password") or "")

    if not identifier or not password:
        return api_error(
            "Username/email and password are required.", 400, "VALIDATION_ERROR"
        )

    user = verify_user_credentials(identifier, password)
    if not user:
        log_activity(
            action="user_login_failed",
            username=identifier,
            status="failed",
            details="Invalid credentials",
            ip_address=request.remote_addr,
        )
        return api_error("Invalid username/email or password.", 401, "INVALID_CREDENTIALS")

    settings = get_user_settings(user["id"])
    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["last_active_ts"] = time.time()
    session["session_timeout_min"] = int(settings["session_timeout_min"])
    csrf_token = ensure_csrf_token()

    log_activity(
        action="user_login",
        user_id=user["id"],
        username=user["username"],
        ip_address=request.remote_addr,
    )
    return jsonify({
        "message": "Signed in successfully.",
        "user": user,
        "settings": settings,
        "csrf_token": csrf_token,
    })


@auth_bp.post("/api/auth/logout")
@csrf_protect
def logout():
    user_id = session.get("user_id")
    username = session.get("username")
    if user_id:
        log_activity(
            action="user_logout",
            user_id=int(user_id),
            username=str(username or ""),
            ip_address=request.remote_addr,
        )
    session.clear()
    ensure_csrf_token()
    return jsonify({"message": "Logged out successfully."})
