"""Memory management algorithms: Paging, Page Replacement (FIFO/LRU/Optimal), Contiguous Allocation."""

from __future__ import annotations

from collections import deque
from typing import Any


def simulate_paging(
    logical_address: int,
    page_size: int,
    num_frames: int,
    page_table: dict[int, int] | None = None,
) -> dict[str, Any]:
    if page_size <= 0:
        raise ValueError("Page size must be a positive integer (bytes).")
    if logical_address < 0:
        raise ValueError("Logical address must be non-negative.")
    if num_frames <= 0:
        raise ValueError("Number of frames must be positive.")

    page_number = logical_address // page_size
    offset = logical_address % page_size

    # Build a deterministic default page table if user didn't supply one
    if page_table is None:
        total_pages = max(num_frames, page_number + 2)
        mapping: dict[int, int | None] = {}
        for p in range(total_pages):
            if p < num_frames:
                # Spread frames non-linearly so mapping is visually instructive
                mapping[p] = (p * 3 + 1) % num_frames
            else:
                mapping[p] = None
    else:
        mapping = {int(k): (int(v) if v is not None else None) for k, v in page_table.items()}

    frame_number = mapping.get(page_number)
    valid = frame_number is not None and 0 <= frame_number < num_frames

    physical_address = (
        frame_number * page_size + offset if valid and frame_number is not None else None
    )

    table_rows = [
        {
            "page": p,
            "frame": f,
            "valid": f is not None and 0 <= f < num_frames,
            "active": p == page_number,
        }
        for p, f in sorted(mapping.items())
    ]

    return {
        "logical_address": logical_address,
        "logical_hex": hex(logical_address),
        "page_size": page_size,
        "num_frames": num_frames,
        "page_number": page_number,
        "offset": offset,
        "frame_number": frame_number if valid else None,
        "physical_address": physical_address,
        "physical_hex": hex(physical_address) if physical_address is not None else None,
        "page_fault": not valid,
        "page_table": table_rows,
        "formula": {
            "page_number": f"{logical_address} // {page_size} = {page_number}",
            "offset": f"{logical_address} % {page_size} = {offset}",
            "physical_address": (
                f"({frame_number} * {page_size}) + {offset} = {physical_address}"
                if valid
                else "Page Fault: Page is not mapped to a valid physical frame."
            ),
        },
    }


def _run_single_replacement(
    algorithm: str, reference_string: list[int], num_frames: int
) -> dict[str, Any]:
    algo = algorithm.strip().lower()
    if algo not in ("fifo", "lru", "optimal"):
        raise ValueError("Algorithm must be one of: fifo, lru, optimal.")
    if num_frames <= 0 or num_frames > 32:
        raise ValueError("Number of frames must be between 1 and 32.")
    if not reference_string:
        raise ValueError("Reference string cannot be empty.")

    frames: list[int] = []
    fifo_queue: deque[int] = deque()
    last_used: dict[int, int] = {}
    steps: list[dict[str, Any]] = []
    faults = 0
    hits = 0

    for idx, page in enumerate(reference_string):
        evicted: int | None = None
        if page in frames:
            status = "HIT"
            hits += 1
            last_used[page] = idx
        else:
            status = "FAULT"
            faults += 1
            if len(frames) < num_frames:
                frames.append(page)
                fifo_queue.append(page)
            else:
                if algo == "fifo":
                    victim = fifo_queue.popleft()
                    replace_pos = frames.index(victim)
                    evicted = victim
                    frames[replace_pos] = page
                    fifo_queue.append(page)
                elif algo == "lru":
                    victim = min(frames, key=lambda p: last_used.get(p, -1))
                    replace_pos = frames.index(victim)
                    evicted = victim
                    frames[replace_pos] = page
                else:  # optimal
                    future = reference_string[idx + 1 :]
                    victim = max(
                        frames,
                        key=lambda p: future.index(p) if p in future else float("inf"),
                    )
                    replace_pos = frames.index(victim)
                    evicted = victim
                    frames[replace_pos] = page
            last_used[page] = idx

        padded_frames = frames + [None] * (num_frames - len(frames))
        steps.append({
            "step": idx + 1,
            "page": page,
            "frames": padded_frames,
            "status": status,
            "evicted": evicted,
            "cumulative_faults": faults,
            "cumulative_hits": hits,
        })

    total = len(reference_string)
    return {
        "algorithm": algo.upper(),
        "frames_count": num_frames,
        "reference_length": total,
        "page_faults": faults,
        "page_hits": hits,
        "hit_ratio": round(hits / total, 4),
        "fault_ratio": round(faults / total, 4),
        "hit_percent": round((hits / total) * 100, 2),
        "fault_percent": round((faults / total) * 100, 2),
        "steps": steps,
    }


def simulate_page_replacement(
    algorithm: str,
    reference_string: list[int],
    num_frames: int,
    compare_all: bool = False,
) -> dict[str, Any]:
    primary = _run_single_replacement(algorithm, reference_string, num_frames)
    if not compare_all:
        return primary
    comparisons = [
        _run_single_replacement(algo, reference_string, num_frames)
        for algo in ("fifo", "lru", "optimal")
    ]
    return {
        "primary": primary,
        "comparisons": [
            {
                "algorithm": c["algorithm"],
                "page_faults": c["page_faults"],
                "page_hits": c["page_hits"],
                "hit_percent": c["hit_percent"],
                "fault_percent": c["fault_percent"],
            }
            for c in comparisons
        ],
    }


def _run_single_allocation(
    strategy: str, blocks: list[int], processes: list[int]
) -> dict[str, Any]:
    strat = strategy.strip().lower()
    if strat not in ("first_fit", "best_fit", "worst_fit"):
        raise ValueError("Strategy must be first_fit, best_fit, or worst_fit.")
    if not blocks or any(int(b) <= 0 for b in blocks):
        raise ValueError("Memory blocks must be positive integers.")
    if not processes or any(int(p) <= 0 for p in processes):
        raise ValueError("Process sizes must be positive integers.")

    remaining = [int(b) for b in blocks]
    occupied = [False] * len(blocks)
    allocations: list[dict[str, Any]] = []
    unallocated: list[dict[str, Any]] = []
    total_internal_frag = 0

    for p_idx, proc_size_raw in enumerate(processes):
        proc_size = int(proc_size_raw)
        candidates = [
            i for i in range(len(remaining)) if not occupied[i] and remaining[i] >= proc_size
        ]

        chosen_idx: int | None = None
        if candidates:
            if strat == "first_fit":
                chosen_idx = candidates[0]
            elif strat == "best_fit":
                chosen_idx = min(candidates, key=lambda i: remaining[i] - proc_size)
            else:  # worst_fit
                chosen_idx = max(candidates, key=lambda i: remaining[i] - proc_size)

        if chosen_idx is not None:
            orig_block = remaining[chosen_idx]
            internal_frag = orig_block - proc_size
            occupied[chosen_idx] = True
            remaining[chosen_idx] = internal_frag
            total_internal_frag += internal_frag
            allocations.append({
                "process": f"P{p_idx + 1}",
                "process_size": proc_size,
                "allocated": True,
                "block_index": chosen_idx + 1,
                "block_size": orig_block,
                "internal_fragmentation": internal_frag,
            })
        else:
            allocations.append({
                "process": f"P{p_idx + 1}",
                "process_size": proc_size,
                "allocated": False,
                "block_index": None,
                "block_size": None,
                "internal_fragmentation": 0,
            })
            unallocated.append({"process": f"P{p_idx + 1}", "size": proc_size})

    free_holes = [remaining[i] for i in range(len(remaining)) if not occupied[i]]
    total_free_holes = sum(free_holes)
    smallest_unallocated = min((u["size"] for u in unallocated), default=0)
    external_frag = (
        total_free_holes
        if unallocated and total_free_holes >= smallest_unallocated
        else 0
    )

    if unallocated and external_frag > 0:
        ext_explanation = (
            f"External fragmentation is {external_frag} KB across {len(free_holes)} free block(s) "
            f"({free_holes}): total free memory is enough for {unallocated[0]['process']} ({smallest_unallocated} KB), "
            "but no single contiguous block is large enough."
        )
    elif unallocated:
        ext_explanation = (
            f"Unallocated processes exist, and total unallocated free space ({total_free_holes} KB) "
            f"is smaller than the smallest waiting process ({smallest_unallocated} KB)."
        )
    else:
        ext_explanation = "All processes were allocated; external fragmentation is 0 KB."

    total_memory = sum(int(b) for b in blocks)
    used_memory = sum(a["process_size"] for a in allocations if a["allocated"])
    return {
        "strategy": strat,
        "label": strat.replace("_", " ").title(),
        "total_memory": total_memory,
        "used_memory": used_memory,
        "utilization_percent": round((used_memory / total_memory) * 100, 2),
        "total_internal_fragmentation": total_internal_frag,
        "total_external_fragmentation": external_frag,
        "external_fragmentation_explanation": ext_explanation,
        "allocations": allocations,
        "unallocated_processes": unallocated,
        "blocks_summary": [
            {
                "block_index": i + 1,
                "original_size": int(blocks[i]),
                "occupied": occupied[i],
                "remaining_free": remaining[i],
            }
            for i in range(len(blocks))
        ],
    }


def simulate_memory_allocation(
    strategy: str,
    blocks: list[int],
    processes: list[int],
    compare_all: bool = True,
) -> dict[str, Any]:
    primary = _run_single_allocation(strategy, blocks, processes)
    if not compare_all:
        return primary
    comparisons = [
        _run_single_allocation(s, blocks, processes)
        for s in ("first_fit", "best_fit", "worst_fit")
    ]
    return {
        "primary": primary,
        "comparisons": [
            {
                "strategy": c["strategy"],
                "label": c["label"],
                "allocated_count": sum(1 for a in c["allocations"] if a["allocated"]),
                "unallocated_count": len(c["unallocated_processes"]),
                "utilization_percent": c["utilization_percent"],
                "total_internal_fragmentation": c["total_internal_fragmentation"],
                "total_external_fragmentation": c["total_external_fragmentation"],
            }
            for c in comparisons
        ],
    }
