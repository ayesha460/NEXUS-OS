"""Tests for Deadlock Analyzer (Banker's Safety & Resource Request)."""

from __future__ import annotations

from backend.services.deadlock_service import (
    run_bankers_safety,
    run_resource_request,
)

SAFE_AVAIL = [3, 3, 2]
SAFE_ALLOC = [
    [0, 1, 0],
    [2, 0, 0],
    [3, 0, 2],
    [2, 1, 1],
    [0, 0, 2],
]
SAFE_MAX = [
    [7, 5, 3],
    [3, 2, 2],
    [9, 0, 2],
    [2, 2, 2],
    [4, 3, 3],
]


def test_bankers_safe_state():
    res = run_bankers_safety(SAFE_AVAIL, SAFE_ALLOC, SAFE_MAX)
    assert res["is_safe"] is True
    assert len(res["safe_sequence"]) == 5
    assert res["need"][0] == [7, 4, 3]
    assert res["final_work"] == [10, 5, 7]


def test_bankers_unsafe_state_detection():
    res = run_bankers_safety(
        available=[0, 0, 0],
        allocation=[[0, 1, 0], [2, 0, 0]],
        maximum=[[7, 5, 3], [3, 2, 2]],
    )
    assert res["is_safe"] is False
    assert res["unfinished_processes"] == ["P0", "P1"]


def test_bankers_resource_request_grant_and_deny(auth_client):
    # P1 requests [1, 0, 2] -> Granted in textbook Banker's example
    granted = run_resource_request(1, [1, 0, 2], SAFE_AVAIL, SAFE_ALLOC, SAFE_MAX)
    assert granted["granted"] is True

    # P0 requests [3, 3, 0] -> Leaves [0,0,2], unsafe -> Denied
    denied = run_resource_request(0, [3, 3, 0], SAFE_AVAIL, SAFE_ALLOC, SAFE_MAX)
    assert denied["granted"] is False

    client, token = auth_client
    api_res = client.post(
        "/api/deadlock/safety",
        headers={"X-CSRF-Token": token},
        json={"available": SAFE_AVAIL, "allocation": SAFE_ALLOC, "maximum": SAFE_MAX},
    )
    assert api_res.status_code == 200
    assert api_res.get_json()["is_safe"] is True
