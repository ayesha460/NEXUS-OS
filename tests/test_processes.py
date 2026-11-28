"""Tests for Linux process listing and termination permission checks."""

from __future__ import annotations

import os
import subprocess
import sys


def test_process_listing_and_summary(auth_client):
    client, _ = auth_client
    res = client.get("/api/processes?limit=25")
    assert res.status_code == 200
    data = res.get_json()
    assert data["summary"]["total"] >= 1
    assert len(data["processes"]) >= 1
    assert len(data["top_cpu"]) <= 5
    assert len(data["top_memory"]) <= 5


def test_process_permission_checks_protect_pid1_and_self(auth_client):
    client, token = auth_client

    # Must reject missing confirmation
    res_no_confirm = client.post(
        "/api/processes/1/terminate",
        headers={"X-CSRF-Token": token},
        json={},
    )
    assert res_no_confirm.status_code == 400

    # Must forbid terminating PID 1
    res_pid1 = client.post(
        "/api/processes/1/terminate",
        headers={"X-CSRF-Token": token},
        json={"confirmed": True},
    )
    assert res_pid1.status_code == 403

    # Must forbid terminating self process
    res_self = client.post(
        f"/api/processes/{os.getpid()}/terminate",
        headers={"X-CSRF-Token": token},
        json={"confirmed": True},
    )
    assert res_self.status_code == 403


def test_process_terminate_user_owned_child_process(auth_client):
    client, token = auth_client
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"])
    try:
        detail = client.get(f"/api/processes/{proc.pid}")
        assert detail.status_code == 200
        assert detail.get_json()["can_terminate"] is True

        term = client.post(
            f"/api/processes/{proc.pid}/terminate",
            headers={"X-CSRF-Token": token},
            json={"confirmed": True},
        )
        assert term.status_code == 200
        assert term.get_json()["pid"] == proc.pid
    finally:
        proc.wait(timeout=5)
