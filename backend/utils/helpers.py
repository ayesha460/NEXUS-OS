"""Formatting and JSON response helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from flask import jsonify


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_uptime(seconds: float) -> str:
    total = max(0, int(seconds))
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{days}d {hours}h {minutes}m {secs}s"


def bytes_to_gb(num_bytes: int | float) -> float:
    return round(float(num_bytes) / (1024 ** 3), 2)


def bytes_to_mb(num_bytes: int | float) -> float:
    return round(float(num_bytes) / (1024 ** 2), 2)


def api_error(message: str, status: int = 400, code: str = "BAD_REQUEST") -> Any:
    return jsonify({"error": message, "code": code}), status
