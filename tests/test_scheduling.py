"""Tests for CPU scheduling algorithms (FCFS, SJF, SRTF, Priority, Round Robin)."""

from __future__ import annotations

import pytest

from backend.services.scheduling_service import (
    compare_scheduling_algorithms,
    run_scheduling_simulation,
)
from os_engine.cpu_scheduler.scheduler import (
    fcfs,
    priority_scheduling,
    round_robin,
    sjf,
    srtf,
)

SAMPLE_PROCS = [
    {"pid": "P1", "arrival": 0, "burst": 5, "priority": 2},
    {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
    {"pid": "P3", "arrival": 2, "burst": 2, "priority": 3},
]


def test_fcfs_known_values_with_idle_gap():
    procs = [
        {"pid": "P1", "arrival": 2, "burst": 3, "priority": 1},
        {"pid": "P2", "arrival": 7, "burst": 2, "priority": 1},
    ]
    metrics, schedule = fcfs(procs)
    assert schedule[0] == {"pid": "IDLE", "start": 0, "end": 2, "is_idle": True}
    assert schedule[2] == {"pid": "IDLE", "start": 5, "end": 7, "is_idle": True}
    by_pid = {m["pid"]: m for m in metrics}
    assert by_pid["P1"]["completion"] == 5
    assert by_pid["P1"]["waiting"] == 0
    assert by_pid["P2"]["completion"] == 9
    assert by_pid["P2"]["response"] == 0


def test_sjf_and_srtf_known_values():
    # Non-preemptive SJF: P1(0..5), then P3(5..7), then P2(7..10)
    m_sjf, _ = sjf(SAMPLE_PROCS)
    sjf_map = {m["pid"]: m for m in m_sjf}
    assert sjf_map["P1"]["completion"] == 5
    assert sjf_map["P3"]["completion"] == 7
    assert sjf_map["P2"]["completion"] == 10

    # Preemptive SRTF: P1(0..1, rem 4), P2(1..4, rem 0), P3(4..6, rem 0), P1(6..10)
    m_srtf, _ = srtf(SAMPLE_PROCS)
    srtf_map = {m["pid"]: m for m in m_srtf}
    assert srtf_map["P2"]["completion"] == 4
    assert srtf_map["P3"]["completion"] == 6
    assert srtf_map["P1"]["completion"] == 10
    assert srtf_map["P1"]["response"] == 0


def test_priority_scheduling_non_preemptive_and_preemptive():
    m_np, sched_np = priority_scheduling(SAMPLE_PROCS, preemptive=False)
    assert len(sched_np) == 3
    np_map = {m["pid"]: m for m in m_np}
    # P1 runs 0..5, then P2 (prio 1) runs 5..8, then P3 (prio 3) runs 8..10
    assert np_map["P2"]["completion"] == 8
    assert np_map["P3"]["completion"] == 10

    m_p, _ = priority_scheduling(SAMPLE_PROCS, preemptive=True)
    p_map = {m["pid"]: m for m in m_p}
    # P2 preempts P1 at t=1 and finishes at 4; P1 resumes 4..8; P3 runs 8..10
    assert p_map["P2"]["completion"] == 4
    assert p_map["P1"]["completion"] == 8


def test_round_robin_known_values():
    procs = [
        {"pid": "P1", "arrival": 0, "burst": 5, "priority": 1},
        {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
        {"pid": "P3", "arrival": 2, "burst": 1, "priority": 1},
    ]
    metrics, _ = round_robin(procs, quantum=2)
    rr_map = {m["pid"]: m for m in metrics}
    # Timeline: P1(0-2), P2(2-4), P3(4-5), P1(5-7), P2(7-8), P1(8-9)
    assert rr_map["P3"]["completion"] == 5
    assert rr_map["P2"]["completion"] == 8
    assert rr_map["P1"]["completion"] == 9


def test_scheduling_api_run_and_compare(auth_client):
    client, token = auth_client
    res = client.post(
        "/api/scheduling/run",
        headers={"X-CSRF-Token": token},
        json={"algorithm": "round_robin", "quantum": 2, "processes": SAMPLE_PROCS},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["summary"]["cpu_utilization"] == 100.0

    cmp_res = client.post(
        "/api/scheduling/compare",
        headers={"X-CSRF-Token": token},
        json={"quantum": 2, "processes": SAMPLE_PROCS},
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.get_json()["comparisons"]) == 6

    with pytest.raises(ValueError):
        run_scheduling_simulation("invalid", SAMPLE_PROCS)
    assert compare_scheduling_algorithms(SAMPLE_PROCS, 2)["process_count"] == 3
