"""Operating System CPU Scheduling Algorithms (FCFS, SJF, SRTF, Priority, Round Robin)."""

from __future__ import annotations

from collections import deque
from typing import Any


def _normalize_processes(processes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not processes:
        raise ValueError("Provide a non-empty processes list.")
    seen_pids: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for raw in processes:
        pid = str(raw["pid"]).strip()
        if not pid:
            raise ValueError("Process ID cannot be empty.")
        if pid in seen_pids:
            raise ValueError(f"Duplicate process ID: {pid}")
        seen_pids.add(pid)
        arrival = int(raw["arrival"])
        burst = int(raw["burst"])
        priority = int(raw.get("priority", 1))
        if arrival < 0:
            raise ValueError(f"Arrival time for {pid} must be non-negative.")
        if burst <= 0:
            raise ValueError(f"Burst time for {pid} must be positive.")
        normalized.append({
            "pid": pid,
            "arrival": arrival,
            "burst": burst,
            "priority": priority,
        })
    return normalized


def _merge_schedule_segments(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for seg in segments:
        if seg["start"] == seg["end"]:
            continue
        if (
            merged
            and merged[-1]["pid"] == seg["pid"]
            and merged[-1]["end"] == seg["start"]
            and merged[-1].get("is_idle", False) == seg.get("is_idle", False)
        ):
            merged[-1]["end"] = seg["end"]
        else:
            merged.append(dict(seg))
    return merged


def calculate_metrics(
    processes: list[dict[str, Any]], schedule: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compute per-process metrics and overall CPU summary from a schedule."""
    non_idle = [item for item in schedule if not item.get("is_idle", False)]
    results: list[dict[str, Any]] = []

    for process in processes:
        pid = process["pid"]
        segs = [item for item in non_idle if item["pid"] == pid]
        first_start = min(item["start"] for item in segs)
        completion = max(item["end"] for item in segs)
        turnaround = completion - process["arrival"]
        waiting = turnaround - process["burst"]
        response = first_start - process["arrival"]

        results.append({
            "pid": pid,
            "arrival": process["arrival"],
            "burst": process["burst"],
            "priority": process["priority"],
            "start": first_start,
            "completion": completion,
            "turnaround": turnaround,
            "waiting": waiting,
            "response": response,
        })

    min_start = min(item["start"] for item in schedule) if schedule else 0
    max_end = max(item["end"] for item in schedule) if schedule else 0
    total_time = max(1, max_end - min_start)
    busy_time = sum(item["end"] - item["start"] for item in non_idle)
    idle_time = max(0, (max_end - min_start) - busy_time)

    # Count context switches between consecutive non-idle CPU bursts of different PIDs
    context_switches = 0
    prev_pid: str | None = None
    for item in non_idle:
        if prev_pid is not None and item["pid"] != prev_pid:
            context_switches += 1
        prev_pid = item["pid"]

    n = len(results)
    summary = {
        "avg_waiting_time": round(sum(r["waiting"] for r in results) / n, 2),
        "avg_turnaround_time": round(sum(r["turnaround"] for r in results) / n, 2),
        "avg_response_time": round(sum(r["response"] for r in results) / n, 2),
        "total_time": max_end - min_start,
        "busy_time": busy_time,
        "idle_time": idle_time,
        "cpu_utilization": round((busy_time / total_time) * 100, 2),
        "throughput": round(n / total_time, 4),
        "context_switches": context_switches,
    }
    return results, summary


def fcfs(processes: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """First Come First Serve (non-preemptive). Tie-break: arrival, then PID."""
    norm = _normalize_processes(processes)
    jobs = sorted(norm, key=lambda p: (p["arrival"], p["pid"]))
    time = 0
    schedule: list[dict[str, Any]] = []

    for p in jobs:
        if time < p["arrival"]:
            schedule.append(
                {"pid": "IDLE", "start": time, "end": p["arrival"], "is_idle": True}
            )
            time = p["arrival"]
        end = time + p["burst"]
        schedule.append({"pid": p["pid"], "start": time, "end": end, "is_idle": False})
        time = end

    metrics, _ = calculate_metrics(norm, schedule)
    return metrics, _merge_schedule_segments(schedule)


def sjf(processes: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Shortest Job First (non-preemptive). Tie-break: burst, arrival, PID."""
    norm = _normalize_processes(processes)
    jobs = [p.copy() for p in norm]
    time = 0
    completed: set[str] = set()
    schedule: list[dict[str, Any]] = []

    while len(completed) < len(jobs):
        available = [
            p for p in jobs if p["pid"] not in completed and p["arrival"] <= time
        ]
        if not available:
            next_arrival = min(
                p["arrival"] for p in jobs if p["pid"] not in completed
            )
            schedule.append(
                {"pid": "IDLE", "start": time, "end": next_arrival, "is_idle": True}
            )
            time = next_arrival
            continue

        p = min(available, key=lambda x: (x["burst"], x["arrival"], x["pid"]))
        end = time + p["burst"]
        schedule.append({"pid": p["pid"], "start": time, "end": end, "is_idle": False})
        time = end
        completed.add(p["pid"])

    metrics, _ = calculate_metrics(norm, schedule)
    return metrics, _merge_schedule_segments(schedule)


def srtf(processes: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Shortest Remaining Time First (preemptive SJF)."""
    norm = _normalize_processes(processes)
    jobs = [p.copy() for p in norm]
    remaining = {p["pid"]: p["burst"] for p in jobs}
    completed: set[str] = set()
    schedule: list[dict[str, Any]] = []
    time = 0

    while len(completed) < len(jobs):
        available = [
            p for p in jobs if p["pid"] not in completed and p["arrival"] <= time
        ]
        if not available:
            next_arrival = min(
                p["arrival"] for p in jobs if p["pid"] not in completed
            )
            schedule.append(
                {"pid": "IDLE", "start": time, "end": next_arrival, "is_idle": True}
            )
            time = next_arrival
            continue

        chosen = min(
            available,
            key=lambda x: (remaining[x["pid"]], x["arrival"], x["pid"]),
        )
        # Advance until either chosen finishes or a new process arrives
        future_arrivals = [
            p["arrival"] for p in jobs if p["arrival"] > time
        ]
        next_event = min(future_arrivals) if future_arrivals else time + remaining[chosen["pid"]]
        step = min(remaining[chosen["pid"]], next_event - time)
        schedule.append(
            {
                "pid": chosen["pid"],
                "start": time,
                "end": time + step,
                "is_idle": False,
            }
        )
        remaining[chosen["pid"]] -= step
        time += step
        if remaining[chosen["pid"]] == 0:
            completed.add(chosen["pid"])

    merged = _merge_schedule_segments(schedule)
    metrics, _ = calculate_metrics(norm, merged)
    return metrics, merged


def priority_scheduling(
    processes: list[dict[str, Any]], preemptive: bool = False
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Priority Scheduling (lower number = higher priority)."""
    norm = _normalize_processes(processes)
    jobs = [p.copy() for p in norm]
    time = 0
    completed: set[str] = set()
    schedule: list[dict[str, Any]] = []

    if not preemptive:
        while len(completed) < len(jobs):
            available = [
                p for p in jobs if p["pid"] not in completed and p["arrival"] <= time
            ]
            if not available:
                next_arrival = min(
                    p["arrival"] for p in jobs if p["pid"] not in completed
                )
                schedule.append(
                    {"pid": "IDLE", "start": time, "end": next_arrival, "is_idle": True}
                )
                time = next_arrival
                continue

            p = min(available, key=lambda x: (x["priority"], x["arrival"], x["pid"]))
            end = time + p["burst"]
            schedule.append(
                {"pid": p["pid"], "start": time, "end": end, "is_idle": False}
            )
            time = end
            completed.add(p["pid"])
    else:
        remaining = {p["pid"]: p["burst"] for p in jobs}
        while len(completed) < len(jobs):
            available = [
                p for p in jobs if p["pid"] not in completed and p["arrival"] <= time
            ]
            if not available:
                next_arrival = min(
                    p["arrival"] for p in jobs if p["pid"] not in completed
                )
                schedule.append(
                    {"pid": "IDLE", "start": time, "end": next_arrival, "is_idle": True}
                )
                time = next_arrival
                continue

            chosen = min(
                available,
                key=lambda x: (x["priority"], x["arrival"], x["pid"]),
            )
            future_arrivals = [p["arrival"] for p in jobs if p["arrival"] > time]
            next_event = (
                min(future_arrivals)
                if future_arrivals
                else time + remaining[chosen["pid"]]
            )
            step = min(remaining[chosen["pid"]], next_event - time)
            schedule.append(
                {
                    "pid": chosen["pid"],
                    "start": time,
                    "end": time + step,
                    "is_idle": False,
                }
            )
            remaining[chosen["pid"]] -= step
            time += step
            if remaining[chosen["pid"]] == 0:
                completed.add(chosen["pid"])

    merged = _merge_schedule_segments(schedule)
    metrics, _ = calculate_metrics(norm, merged)
    return metrics, merged


def round_robin(
    processes: list[dict[str, Any]], quantum: int = 2
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Round Robin scheduling with configurable positive integer time quantum."""
    if int(quantum) <= 0:
        raise ValueError("Time quantum must be greater than zero.")
    quantum = int(quantum)
    norm = _normalize_processes(processes)
    jobs = sorted([p.copy() for p in norm], key=lambda p: (p["arrival"], p["pid"]))

    remaining = {p["pid"]: p["burst"] for p in jobs}
    completed: set[str] = set()
    schedule: list[dict[str, Any]] = []
    queue: deque[dict[str, Any]] = deque()
    time = 0
    index = 0

    while len(completed) < len(jobs):
        while index < len(jobs) and jobs[index]["arrival"] <= time:
            queue.append(jobs[index])
            index += 1

        if not queue:
            next_arrival = jobs[index]["arrival"]
            schedule.append(
                {"pid": "IDLE", "start": time, "end": next_arrival, "is_idle": True}
            )
            time = next_arrival
            continue

        p = queue.popleft()
        pid = p["pid"]
        start = time
        duration = min(quantum, remaining[pid])
        time += duration
        remaining[pid] -= duration

        schedule.append({"pid": pid, "start": start, "end": time, "is_idle": False})

        while index < len(jobs) and jobs[index]["arrival"] <= time:
            queue.append(jobs[index])
            index += 1

        if remaining[pid] > 0:
            queue.append(p)
        else:
            completed.add(pid)

    merged = _merge_schedule_segments(schedule)
    metrics, _ = calculate_metrics(norm, merged)
    return metrics, merged
