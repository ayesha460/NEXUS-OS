"""Security decorators, CSRF protection, rate limiting, and path/PID guards."""

from __future__ import annotations

import functools
import hmac
import os
import secrets
import time
from pathlib import Path
from typing import Any, Callable

from flask import current_app, jsonify, redirect, request, session, url_for

from backend.extensions import rate_limiter
from backend.models.user import get_user_by_id

PROTECTED_PROCESS_NAMES = frozenset({
    "init",
    "systemd",
    "kthreadd",
    "ksoftirqd",
    "kworker",
    "rcu_sched",
    "migration",
    "watchdog",
    "sshd",
    "dbus-daemon",
    "journald",
    "systemd-journald",
    "systemd-udevd",
    "wsl-init",
    "relay",
})


def ensure_csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return str(token)


def validate_csrf_token() -> bool:
    expected = session.get("csrf_token")
    if not expected:
        return False
    provided = request.headers.get("X-CSRF-Token")
    if not provided:
        if request.is_json:
            payload = request.get_json(silent=True) or {}
            provided = payload.get("csrf_token")
        else:
            provided = request.form.get("csrf_token")
    if not provided or not isinstance(provided, str):
        return False
    return hmac.compare_digest(expected, provided)


def check_session_freshness() -> bool:
    user_id = session.get("user_id")
    if not user_id:
        return False
    last_active = session.get("last_active_ts")
    timeout_min = int(
        session.get(
            "session_timeout_min",
            current_app.config.get("SESSION_LIFETIME_MINUTES", 60),
        )
    )
    now = time.time()
    if last_active is not None and (now - float(last_active)) > timeout_min * 60:
        session.clear()
        return False
    user = get_user_by_id(int(user_id))
    if not user or not user["is_active"]:
        session.clear()
        return False
    session["last_active_ts"] = now
    return True


def login_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Require an authenticated, non-expired session for API or page routes."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not check_session_freshness():
            if request.path.startswith("/api/"):
                return (
                    jsonify({
                        "error": "Authentication required or session expired.",
                        "code": "UNAUTHORIZED",
                    }),
                    401,
                )
            return redirect(url_for("dashboard.login_page", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def csrf_protect(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Require a valid CSRF token on state-changing requests."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if not validate_csrf_token():
                return (
                    jsonify({
                        "error": "Invalid or missing CSRF token.",
                        "code": "CSRF_FAILED",
                    }),
                    403,
                )
        return fn(*args, **kwargs)

    return wrapper


def rate_limit(
    scope: str, max_requests: int | None = None, window_seconds: int | None = None
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Sliding-window rate limiting keyed by scope + client IP."""

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            limit = max_requests or int(
                current_app.config.get("RATE_LIMIT_LOGIN_MAX", 10)
            )
            window = window_seconds or int(
                current_app.config.get("RATE_LIMIT_LOGIN_WINDOW_SEC", 300)
            )
            client_ip = request.remote_addr or "unknown"
            key = f"{scope}:{client_ip}"
            allowed, retry_after = rate_limiter.is_allowed(key, limit, window)
            if not allowed:
                resp = jsonify({
                    "error": f"Too many requests. Try again in {retry_after} seconds.",
                    "code": "RATE_LIMITED",
                    "retry_after": retry_after,
                })
                resp.status_code = 429
                resp.headers["Retry-After"] = str(retry_after)
                return resp
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def resolve_sandbox_path(sandbox_root: Path, relative_path: str = "") -> Path:
    """Resolve a user-supplied relative path safely inside sandbox_root."""
    if "\x00" in relative_path:
        raise ValueError("Invalid null byte in path")

    root_resolved = sandbox_root.resolve()
    cleaned = relative_path.strip().lstrip("/\\")
    if not cleaned or cleaned == ".":
        return root_resolved

    candidate = (root_resolved / cleaned).resolve()
    if not candidate.is_relative_to(root_resolved):
        raise PermissionError("Access outside NEXUS sandbox is forbidden")
    return candidate


def is_protected_process(pid: int, name: str = "") -> tuple[bool, str]:
    """Check whether a PID is protected against termination."""
    if pid <= 1:
        return True, "PID 1 (init/systemd) and kernel PIDs cannot be terminated"
    if pid == os.getpid():
        return True, "Cannot terminate the active NEXUS OS backend process"
    lowered = (name or "").strip().lower()
    if lowered in PROTECTED_PROCESS_NAMES or lowered.startswith("kworker/"):
        return True, f"Protected system/kernel process '{name}' cannot be terminated"
    return False, ""
