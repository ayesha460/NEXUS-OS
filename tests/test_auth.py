"""Tests for Authentication, Session Security, CSRF, and Rate Limiting."""

from __future__ import annotations

import time


def test_protected_routes_require_authentication(client):
    assert client.get("/api/system/overview").status_code == 401
    assert client.get("/api/processes").status_code == 401
    assert client.get("/app/dashboard").status_code == 302


def test_csrf_protection_enforced_on_mutations(client):
    res = client.post(
        "/api/auth/register",
        json={
            "username": "nocsrf",
            "email": "nocsrf@example.edu",
            "full_name": "No CSRF",
            "password": "Password123",
        },
    )
    assert res.status_code == 403
    assert res.get_json()["code"] == "CSRF_FAILED"


def test_register_login_logout_and_session_expiry(client):
    csrf = client.get("/api/auth/csrf-token").get_json()["csrf_token"]

    reg = client.post(
        "/api/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "username": "ayesha01",
            "email": "ayesha@example.edu",
            "full_name": "Ayesha Khan",
            "password": "Password123",
        },
    )
    assert reg.status_code == 201
    token = reg.get_json()["csrf_token"]

    # First registered user is admin
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.get_json()["user"]["role"] == "admin"

    # Logout
    out = client.post("/api/auth/logout", headers={"X-CSRF-Token": token})
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Wrong password rejected
    csrf2 = client.get("/api/auth/csrf-token").get_json()["csrf_token"]
    bad = client.post(
        "/api/auth/login",
        headers={"X-CSRF-Token": csrf2},
        json={"identifier": "ayesha01", "password": "WrongPassword1"},
    )
    assert bad.status_code == 401

    # Correct login succeeds
    good = client.post(
        "/api/auth/login",
        headers={"X-CSRF-Token": csrf2},
        json={"identifier": "ayesha01", "password": "Password123"},
    )
    assert good.status_code == 200

    # Expired session rejected
    with client.session_transaction() as sess:
        sess["last_active_ts"] = time.time() - 7200
        sess["session_timeout_min"] = 30
    assert client.get("/api/auth/me").status_code == 401
