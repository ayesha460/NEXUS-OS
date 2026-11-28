"""User model and authentication persistence helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from backend.models.database import get_connection


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_user(row: Any, include_hash: bool = False) -> dict[str, Any] | None:
    if row is None:
        return None
    data = {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "last_login_at": row["last_login_at"],
    }
    if include_hash:
        data["password_hash"] = row["password_hash"]
    return data


def count_users(db_path: Path | str | None = None) -> int:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
        return int(row["cnt"]) if row else 0


def get_user_by_id(
    user_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return _row_to_user(row)


def get_user_by_username_or_email(
    identifier: str,
    include_hash: bool = False,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    cleaned = identifier.strip()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (cleaned, cleaned),
        ).fetchone()
        return _row_to_user(row, include_hash=include_hash)


def create_user(
    username: str,
    email: str,
    full_name: str,
    password: str,
    role: str = "operator",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    now = _utc_now_iso()
    pw_hash = generate_password_hash(password)
    with get_connection(db_path) as conn:
        # First registered user becomes admin automatically if no admin exists yet
        existing_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM users"
        ).fetchone()["cnt"]
        assigned_role = "admin" if existing_count == 0 else role
        cursor = conn.execute(
            """
            INSERT INTO users (username, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (username.strip(), email.strip().lower(), full_name.strip(), pw_hash, assigned_role, now),
        )
        user_id = int(cursor.lastrowid)
        conn.execute(
            """
            INSERT OR IGNORE INTO user_settings (user_id, updated_at)
            VALUES (?, ?)
            """,
            (user_id, now),
        )
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return _row_to_user(row)  # type: ignore[return-value]


def verify_user_credentials(
    identifier: str, password: str, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    user = get_user_by_username_or_email(
        identifier, include_hash=True, db_path=db_path
    )
    if not user or not user["is_active"]:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (now, user["id"]),
        )
    user.pop("password_hash", None)
    user["last_login_at"] = now
    return user


def update_user_profile(
    user_id: int,
    full_name: str,
    email: str,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
            (full_name.strip(), email.strip().lower(), user_id),
        )
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return _row_to_user(row)


def update_user_password(
    user_id: int,
    current_password: str,
    new_password: str,
    db_path: Path | str | None = None,
) -> bool:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not row or not check_password_hash(row["password_hash"], current_password):
            return False
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), user_id),
        )
        return True
