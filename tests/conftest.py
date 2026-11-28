"""Pytest fixtures for NEXUS OS 2.0 test suite."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from backend.app import create_app
from backend.config import TestConfig
from backend.extensions import rate_limiter


@pytest.fixture()
def app(tmp_path: Path):
    rate_limiter.reset()

    class LocalTestConfig(TestConfig):
        DATABASE_PATH = tmp_path / "test_nexus.db"
        SANDBOX_DIR = tmp_path / "test_sandbox"
        LOG_DIR = tmp_path / "test_logs"

    application = create_app(LocalTestConfig)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_client(client):
    """Test client authenticated as a newly registered test operator."""
    csrf_res = client.get("/api/auth/csrf-token")
    token = csrf_res.get_json()["csrf_token"]

    reg_res = client.post(
        "/api/auth/register",
        headers={"X-CSRF-Token": token},
        json={
            "username": "tester01",
            "email": "tester01@example.edu",
            "full_name": "Test Operator",
            "password": "Password123",
        },
    )
    assert reg_res.status_code == 201
    new_token = reg_res.get_json()["csrf_token"]
    return client, new_token
