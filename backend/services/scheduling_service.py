"""CPU scheduling service wrapping the OS Engine scheduler algorithms."""

from __future__ import annotations

from typing import Any

from os_engine.cpu_scheduler.scheduler import (
    calculate_metrics,
    fcfs,
    priority_scheduling,
    round_robin,
    sjf,
    srtf,
)

ALGORITHM_META = {
    "fcfs": {
        "label": "First Come First Serve (FCFS)",
        "preemptive": False,
        "assumptions": "Non-preemptive FIFO order by arrival time; ties broken lexicographically by PID.",
    },
    "sjf": {
        "label": "Shortest Job First (SJF)",
        "preemptive": False,
        "assumptions": "Non-preemptive shortest burst time among arrived processes; ties broken by arrival time, then PID.",
    },
    "srtf": {
        "label": "Shortest Remaining Time First (SRTF)",
        "preemptive": True,
        "assumptions": "Preemptive SJF; checks for shorter remaining burst whenever a new process arrives.",
    },
    "priority": {
        "label": "Priority Scheduling (Non-Preemptive)",
        "preemptive": False,
        "assumptions": "Lower numerical priority value indicates higher priority; ties broken by arrival time, then PID.",
    },
    "priority_preemptive": {
        "label": "Priority Scheduling (Preemptive)",
        "preemptive": True,
        "assumptions": "Lower numerical priority value indicates higher priority; preempts running job if a higher-priority job arrives.",
    },
    "round_robin": {
        "label": "Round Robin (RR)",
        "preemptive": True,
        "assumptions": "Time-sliced FIFO ready queue with configurable quantum; new arrivals at tick t enter before re-queued preempted job.",
    },
}


def run_scheduling_simulation(
    algorithm: str, processes: list[dict[str, Any]], quantum: int = 2
) -> dict[str, Any]:
    algo = algorithm.strip().lower()
    if algo not in ALGORITHM_META:
        raise ValueError(
            f"Unsupported algorithm '{algorithm}'. Choose from: {', '.join(ALGORITHM_META)}."
        )

    if algo == "fcfs":
        metrics, schedule = fcfs(processes)
    elif algo == "sjf":
        metrics, schedule = sjf(processes)
    elif algo == "srtf":
        metrics, schedule = srtf(processes)
    elif algo == "priority":
        metrics, schedule = priority_scheduling(processes, preemptive=False)
    elif algo == "priority_preemptive":
        metrics, schedule = priority_scheduling(processes, preemptive=True)
    else:
        metrics, schedule = round_robin(processes, quantum=quantum)

    _, summary = calculate_metrics(
        [
            {
                "pid": str(p["pid"]).strip(),
                "arrival": int(p["arrival"]),
                "burst": int(p["burst"]),
                "priority": int(p.get("priority", 1)),
            }
            for p in processes
        ],
        schedule,
    )
    return {
        "algorithm": algo,
        "label": ALGORITHM_META[algo]["label"],
        "preemptive": ALGORITHM_META[algo]["preemptive"],
        "assumptions": ALGORITHM_META[algo]["assumptions"],
        "quantum": int(quantum) if algo == "round_robin" else None,
        "metrics": metrics,
        "summary": summary,
        "schedule": schedule,
    }


def compare_scheduling_algorithms(
    processes: list[dict[str, Any]], quantum: int = 2
) -> dict[str, Any]:
    algorithms = [
        "fcfs",
        "sjf",
        "srtf",
        "priority",
        "priority_preemptive",
        "round_robin",
    ]
    results = [
        run_scheduling_simulation(algo, processes, quantum=quantum)
        for algo in algorithms
    ]
    best_waiting = min(results, key=lambda r: r["summary"]["avg_waiting_time"])
    best_turnaround = min(
        results, key=lambda r: r["summary"]["avg_turnaround_time"]
    )
    return {
        "quantum": int(quantum),
        "process_count": len(processes),
        "comparisons": results,
        "recommendation": {
            "lowest_avg_waiting": best_waiting["algorithm"],
            "lowest_avg_turnaround": best_turnaround["algorithm"],
        },
    }
