"""Deadlock Analyzer: Banker's Safety Algorithm, Resource Request, and RAG builder."""

from __future__ import annotations

from typing import Any


def _validate_matrices(
    available: list[int],
    allocation: list[list[int]],
    maximum: list[list[int]],
) -> tuple[list[int], list[list[int]], list[list[int]], list[list[int]]]:
    if not allocation or not maximum:
        raise ValueError("Allocation and Maximum matrices cannot be empty.")
    n = len(allocation)
    if len(maximum) != n:
        raise ValueError("Allocation and Maximum must have the same number of processes.")
    m = len(available)
    if m == 0:
        raise ValueError("Available vector must contain at least one resource type.")

    avail = [int(x) for x in available]
    if any(x < 0 for x in avail):
        raise ValueError("Available resources must be non-negative.")

    alloc: list[list[int]] = []
    max_mat: list[list[int]] = []
    need: list[list[int]] = []

    for i in range(n):
        if len(allocation[i]) != m or len(maximum[i]) != m:
            raise ValueError(
                f"Process P{i} row length must match number of resource types ({m})."
            )
        a_row = [int(v) for v in allocation[i]]
        m_row = [int(v) for v in maximum[i]]
        if any(v < 0 for v in a_row) or any(v < 0 for v in m_row):
            raise ValueError("Matrix values must be non-negative integers.")
        n_row = []
        for j in range(m):
            if a_row[j] > m_row[j]:
                raise ValueError(
                    f"Allocation[{i}][{j}] ({a_row[j]}) cannot exceed Maximum[{i}][{j}] ({m_row[j]})."
                )
            n_row.append(m_row[j] - a_row[j])
        alloc.append(a_row)
        max_mat.append(m_row)
        need.append(n_row)

    return avail, alloc, max_mat, need


def _build_rag_graph(
    avail: list[int],
    alloc: list[list[int]],
    need: list[list[int]],
) -> dict[str, Any]:
    n = len(alloc)
    m = len(avail)
    total_instances = [
        avail[j] + sum(alloc[i][j] for i in range(n)) for j in range(m)
    ]
    nodes = [
        {"id": f"P{i}", "type": "process", "label": f"P{i}"} for i in range(n)
    ] + [
        {
            "id": f"R{j}",
            "type": "resource",
            "label": f"R{j}",
            "total": total_instances[j],
            "available": avail[j],
        }
        for j in range(m)
    ]
    edges: list[dict[str, Any]] = []
    for i in range(n):
        for j in range(m):
            if alloc[i][j] > 0:
                edges.append({
                    "from": f"R{j}",
                    "to": f"P{i}",
                    "kind": "assignment",
                    "weight": alloc[i][j],
                })
            if need[i][j] > 0:
                edges.append({
                    "from": f"P{i}",
                    "to": f"R{j}",
                    "kind": "need",
                    "weight": need[i][j],
                })
    return {"nodes": nodes, "edges": edges}


def run_bankers_safety(
    available: list[int],
    allocation: list[list[int]],
    maximum: list[list[int]],
) -> dict[str, Any]:
    avail, alloc, max_mat, need = _validate_matrices(
        available, allocation, maximum
    )
    n = len(alloc)
    m = len(avail)

    work = list(avail)
    finish = [False] * n
    safe_sequence: list[str] = []
    steps: list[dict[str, Any]] = []

    while len(safe_sequence) < n:
        progressed = False
        for i in range(n):
            if finish[i]:
                continue
            can_run = all(need[i][j] <= work[j] for j in range(m))
            if can_run:
                work_before = list(work)
                work = [work[j] + alloc[i][j] for j in range(m)]
                finish[i] = True
                safe_sequence.append(f"P{i}")
                steps.append({
                    "step": len(safe_sequence),
                    "process": f"P{i}",
                    "work_before": work_before,
                    "need": list(need[i]),
                    "allocation": list(alloc[i]),
                    "work_after": list(work),
                    "satisfied": True,
                })
                progressed = True
                break
        if not progressed:
            break

    is_safe = all(finish)
    unfinished = [f"P{i}" for i in range(n) if not finish[i]]

    if is_safe:
        summary = (
            f"System is in a SAFE state. Safe execution sequence: "
            f"{' -> '.join(safe_sequence)}."
        )
    else:
        summary = (
            f"System is in an UNSAFE state. Processes {unfinished} could not be guaranteed "
            "to finish under worst-case maximum demand. Note: an unsafe state indicates deadlock "
            "is possible, not that deadlock has already occurred."
        )

    return {
        "is_safe": is_safe,
        "safe_sequence": safe_sequence,
        "unfinished_processes": unfinished,
        "available": avail,
        "final_work": work,
        "allocation": alloc,
        "maximum": max_mat,
        "need": need,
        "steps": steps,
        "summary": summary,
        "rag": _build_rag_graph(avail, alloc, need),
    }


def run_resource_request(
    process_index: int,
    request_vec: list[int],
    available: list[int],
    allocation: list[list[int]],
    maximum: list[list[int]],
) -> dict[str, Any]:
    avail, alloc, max_mat, need = _validate_matrices(
        available, allocation, maximum
    )
    n = len(alloc)
    m = len(avail)

    if process_index < 0 or process_index >= n:
        raise ValueError(f"process_index must be between 0 and {n - 1}.")
    if len(request_vec) != m:
        raise ValueError(f"Request vector must have length {m}.")

    req = [int(v) for v in request_vec]
    if any(v < 0 for v in req):
        raise ValueError("Request values must be non-negative.")

    # Step 1: Request <= Need
    if any(req[j] > need[process_index][j] for j in range(m)):
        return {
            "granted": False,
            "reason": (
                f"Denied: Process P{process_index} requested {req}, which exceeds its "
                f"declared remaining Need {need[process_index]}."
            ),
            "check_need_passed": False,
            "check_available_passed": False,
            "safety_result": None,
        }

    # Step 2: Request <= Available
    if any(req[j] > avail[j] for j in range(m)):
        return {
            "granted": False,
            "reason": (
                f"Must Wait: Process P{process_index} requested {req}, which exceeds "
                f"currently Available resources {avail}."
            ),
            "check_need_passed": True,
            "check_available_passed": False,
            "safety_result": None,
        }

    # Step 3: Tentatively allocate and check safety
    new_avail = [avail[j] - req[j] for j in range(m)]
    new_alloc = [list(row) for row in alloc]
    new_alloc[process_index] = [
        alloc[process_index][j] + req[j] for j in range(m)
    ]

    safety_result = run_bankers_safety(new_avail, new_alloc, max_mat)
    if safety_result["is_safe"]:
        return {
            "granted": True,
            "reason": (
                f"Granted: Request {req} for P{process_index} keeps the system in a SAFE state "
                f"({' -> '.join(safety_result['safe_sequence'])})."
            ),
            "check_need_passed": True,
            "check_available_passed": True,
            "safety_result": safety_result,
        }

    return {
        "granted": False,
        "reason": (
            f"Denied (Rollback): Granting {req} to P{process_index} would lead to an UNSAFE state "
            f"for processes {safety_result['unfinished_processes']}. Resources remain unallocated."
        ),
        "check_need_passed": True,
        "check_available_passed": True,
        "safety_result": safety_result,
    }
