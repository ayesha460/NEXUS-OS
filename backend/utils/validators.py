"""Input validation helpers for NEXUS OS 2.0 API endpoints."""

from __future__ import annotations

import re
from typing import Any

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9._ -]{1,120}$")


def validate_registration_payload(data: dict[str, Any]) -> tuple[bool, str]:
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip()
    full_name = str(data.get("full_name", "")).strip()
    password = str(data.get("password", ""))

    if not USERNAME_RE.match(username):
        return (
            False,
            "Username must be 3-32 characters (letters, numbers, _, ., -).",
        )
    if not EMAIL_RE.match(email):
        return False, "Please provide a valid email address."
    if len(full_name) < 2 or len(full_name) > 80:
        return False, "Full name must be between 2 and 80 characters."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(c.isalpha() for c in password) or not any(
        c.isdigit() for c in password
    ):
        return (
            False,
            "Password must include at least one letter and one number.",
        )
    return True, ""


def validate_safe_filename(name: str) -> str:
    cleaned = name.strip()
    if not cleaned or cleaned in (".", ".."):
        raise ValueError("Invalid file or folder name.")
    if "/" in cleaned or "\\" in cleaned or "\x00" in cleaned:
        raise ValueError("Name cannot contain path separators.")
    if not SAFE_NAME_RE.match(cleaned):
        raise ValueError(
            "Name may only contain letters, numbers, spaces, dots, underscores, and hyphens."
        )
    return cleaned


def parse_positive_int(
    value: Any, field_name: str, minimum: int = 1, maximum: int = 1_000_000
) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer.") from exc
    if parsed < minimum or parsed > maximum:
        raise ValueError(
            f"{field_name} must be between {minimum} and {maximum}."
        )
    return parsed


def parse_non_negative_int(
    value: Any, field_name: str, maximum: int = 1_000_000
) -> int:
    return parse_positive_int(value, field_name, minimum=0, maximum=maximum)
