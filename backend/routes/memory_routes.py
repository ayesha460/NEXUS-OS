"""Memory Management Lab API routes: Paging, Page Replacement, Allocation."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.services.memory_service import (
    simulate_memory_allocation,
    simulate_page_replacement,
    simulate_paging,
)
from backend.utils.helpers import api_error
from backend.utils.security import csrf_protect, login_required
from backend.utils.validators import parse_non_negative_int, parse_positive_int

memory_bp = Blueprint("memory", __name__)


@memory_bp.post("/api/memory/paging")
@login_required
@csrf_protect
def paging():
    data = request.get_json(silent=True) or {}
    try:
        raw_addr = data.get("logical_address")
        if isinstance(raw_addr, str) and raw_addr.strip().lower().startswith("0x"):
            logical_addr = int(raw_addr.strip(), 16)
        else:
            logical_addr = parse_non_negative_int(
                raw_addr, "logical_address", maximum=100_000_000
            )
        page_size = parse_positive_int(
            data.get("page_size", 1024), "page_size", minimum=1, maximum=1_048_576
        )
        num_frames = parse_positive_int(
            data.get("num_frames", 8), "num_frames", minimum=1, maximum=64
        )
        page_table = data.get("page_table")
        if page_table is not None and not isinstance(page_table, dict):
            raise ValueError("page_table must be an object mapping page -> frame.")

        return jsonify(
            simulate_paging(
                logical_address=logical_addr,
                page_size=page_size,
                num_frames=num_frames,
                page_table=page_table,
            )
        )
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "PAGING_ERROR")


@memory_bp.post("/api/memory/replacement")
@login_required
@csrf_protect
def page_replacement():
    data = request.get_json(silent=True) or {}
    try:
        algorithm = str(data.get("algorithm", "fifo"))
        frames = parse_positive_int(
            data.get("frames", 3), "frames", minimum=1, maximum=32
        )
        raw_ref = data.get("reference_string", [])
        if isinstance(raw_ref, str):
            ref_list = [
                int(tok)
                for tok in raw_ref.replace(",", " ").split()
                if tok.strip()
            ]
        elif isinstance(raw_ref, list):
            ref_list = [int(x) for x in raw_ref]
        else:
            raise ValueError("reference_string must be a list of integers.")

        if not ref_list or len(ref_list) > 60:
            raise ValueError(
                "Reference string must contain between 1 and 60 page numbers."
            )
        if any(p < 0 for p in ref_list):
            raise ValueError("Page numbers must be non-negative integers.")

        compare_all = bool(data.get("compare", True))
        return jsonify(
            simulate_page_replacement(
                algorithm=algorithm,
                reference_string=ref_list,
                num_frames=frames,
                compare_all=compare_all,
            )
        )
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "REPLACEMENT_ERROR")


@memory_bp.post("/api/memory/allocation")
@login_required
@csrf_protect
def memory_allocation():
    data = request.get_json(silent=True) or {}
    try:
        strategy = str(data.get("strategy", "first_fit"))
        blocks = [int(b) for b in data.get("blocks", [])]
        processes = [int(p) for p in data.get("processes", [])]
        if not blocks or not processes:
            raise ValueError("Provide non-empty blocks and processes arrays.")
        if len(blocks) > 30 or len(processes) > 30:
            raise ValueError("Maximum 30 blocks and 30 processes allowed.")
        compare_all = bool(data.get("compare", True))
        return jsonify(
            simulate_memory_allocation(
                strategy=strategy,
                blocks=blocks,
                processes=processes,
                compare_all=compare_all,
            )
        )
    except (TypeError, ValueError) as exc:
        return api_error(str(exc), 400, "ALLOCATION_ERROR")
