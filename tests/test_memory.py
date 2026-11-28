"""Tests for Memory Management algorithms (Paging, FIFO/LRU/Optimal, First/Best/Worst Fit)."""

from __future__ import annotations

from backend.services.memory_service import (
    simulate_memory_allocation,
    simulate_page_replacement,
    simulate_paging,
)


def test_paging_translation():
    res = simulate_paging(
        logical_address=2560,
        page_size=1024,
        num_frames=8,
        page_table={0: 3, 1: 5, 2: 6},
    )
    assert res["page_number"] == 2
    assert res["offset"] == 512
    assert res["frame_number"] == 6
    assert res["physical_address"] == 6 * 1024 + 512
    assert res["page_fault"] is False


def test_page_replacement_fifo_lru_optimal():
    # Classic textbook string: 7 0 1 2 0 3 0 4 2 3 0 3 2 with 3 frames -> FIFO: 10 faults? Wait:
    # Let's check exact known trace for [7,0,1,2,0,3,0,4,2,3,0,3,2] with 3 frames:
    # FIFO: 7(F),0(F),1(F),2(F),0(H),3(F),0(F),4(F),2(F),3(F),0(F),3(H),2(H) -> 10 faults, 3 hits
    # LRU:  7(F),0(F),1(F),2(F),0(H),3(F),0(H),4(F),2(F),3(F),0(F),3(H),2(H) -> 9 faults, 4 hits
    # OPT:  7(F),0(F),1(F),2(F),0(H),3(F),0(H),4(F),2(H),3(H),0(H),3(H),2(H) -> 6? Let's trace:
    # [7],[7,0],[7,0,1],[2,0,1](evict 7),0(H),[2,0,3](evict 1),0(H),[2,4,3](evict 0? next use: 2@8, 3@9, 0@10 -> evict 0!),
    # Wait: 4(F) -> [2,4,3], then 2(H), 3(H), 0(F)->evict 4 -> 7 faults, 6 hits!
    ref = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]
    fifo = simulate_page_replacement("fifo", ref, 3, compare_all=False)
    lru = simulate_page_replacement("lru", ref, 3, compare_all=False)
    opt = simulate_page_replacement("optimal", ref, 3, compare_all=False)

    assert fifo["page_faults"] == 10
    assert lru["page_faults"] == 9
    assert opt["page_faults"] == 7
    assert opt["page_hits"] == 6


def test_memory_allocation_first_best_worst_fit():
    blocks = [100, 500, 200, 300, 600]
    procs = [212, 417, 112, 426]

    ff = simulate_memory_allocation("first_fit", blocks, procs, compare_all=False)
    bf = simulate_memory_allocation("best_fit", blocks, procs, compare_all=False)
    wf = simulate_memory_allocation("worst_fit", blocks, procs, compare_all=False)

    # First Fit: 212->500(#2), 417->600(#5), 112->200(#3), 426->unallocated
    assert [a["block_index"] for a in ff["allocations"]] == [2, 5, 3, None]
    assert len(ff["unallocated_processes"]) == 1

    # Best Fit: 212->300(#4), 417->500(#2), 112->200(#3), 426->600(#5) -> all allocated!
    assert [a["block_index"] for a in bf["allocations"]] == [4, 2, 3, 5]
    assert len(bf["unallocated_processes"]) == 0

    # Worst Fit: 212->600(#5), 417->500(#2), 112->300(#4), 426->unallocated
    assert [a["block_index"] for a in wf["allocations"]] == [5, 2, 4, None]


def test_memory_api_endpoints(auth_client):
    client, token = auth_client
    r1 = client.post(
        "/api/memory/paging",
        headers={"X-CSRF-Token": token},
        json={"logical_address": "0x400", "page_size": 1024, "num_frames": 4},
    )
    assert r1.status_code == 200
    assert r1.get_json()["page_number"] == 1

    r2 = client.post(
        "/api/memory/replacement",
        headers={"X-CSRF-Token": token},
        json={"algorithm": "lru", "frames": 3, "reference_string": [1, 2, 3, 1]},
    )
    assert r2.status_code == 200

    r3 = client.post(
        "/api/memory/allocation",
        headers={"X-CSRF-Token": token},
        json={"strategy": "best_fit", "blocks": [100, 200], "processes": [90]},
    )
    assert r3.status_code == 200
