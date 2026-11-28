"""Application configuration for NEXUS OS 2.0."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _resolve_path(env_val: str | None, default_rel: str) -> Path:
    raw = (env_val or default_rel).strip()
    p = Path(raw)
    return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()


def _load_or_create_secret_key(db_dir: Path) -> str:
    """Load secret key from env or a local untracked runtime file (never hardcoded)."""
    env_key = os.environ.get("NEXUS_SECRET_KEY", "").strip()
    if env_key:
        return env_key

    db_dir.mkdir(parents=True, exist_ok=True)
    key_file = db_dir / ".secret_key"
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored

    generated = secrets.token_hex(32)
    key_file.write_text(generated, encoding="utf-8")
    try:
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    return generated


class Config:
    PROJECT_ROOT = PROJECT_ROOT
    FRONTEND_DIR = PROJECT_ROOT / "frontend"
    DATABASE_DIR = PROJECT_ROOT / "database"
    DATABASE_PATH = _resolve_path(
        os.environ.get("NEXUS_DB_PATH"), "database/nexus_os.db"
    )
    SANDBOX_DIR = _resolve_path(
        os.environ.get("NEXUS_SANDBOX_DIR"), "nexus_sandbox"
    )
    LOG_DIR = PROJECT_ROOT / "logs"

    SECRET_KEY = _load_or_create_secret_key(DATABASE_DIR)

    SESSION_COOKIE_NAME = "nexus_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    SESSION_LIFETIME_MINUTES = int(
        os.environ.get("SESSION_LIFETIME_MINUTES", "60")
    )
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_LIFETIME_MINUTES)

    RATE_LIMIT_LOGIN_MAX = int(os.environ.get("RATE_LIMIT_LOGIN_MAX", "10"))
    RATE_LIMIT_LOGIN_WINDOW_SEC = int(
        os.environ.get("RATE_LIMIT_LOGIN_WINDOW_SEC", "300")
    )

    METRICS_SAMPLE_INTERVAL_SEC = max(
        2, int(os.environ.get("METRICS_SAMPLE_INTERVAL_SEC", "5"))
    )
    METRICS_RETENTION_DAYS = max(
        1, int(os.environ.get("METRICS_RETENTION_DAYS", "7"))
    )
    CPU_ALERT_THRESHOLD = float(os.environ.get("CPU_ALERT_THRESHOLD", "85"))
    MEMORY_ALERT_THRESHOLD = float(
        os.environ.get("MEMORY_ALERT_THRESHOLD", "85")
    )
    DISK_ALERT_THRESHOLD = float(os.environ.get("DISK_ALERT_THRESHOLD", "90"))

    ENABLE_BACKGROUND_SAMPLER = (
        os.environ.get("NEXUS_DISABLE_SAMPLER", "0") != "1"
    )
    TESTING = False


class TestConfig(Config):
    TESTING = True
    ENABLE_BACKGROUND_SAMPLER = False
    SESSION_COOKIE_SECURE = False
