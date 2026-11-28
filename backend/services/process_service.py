"""Linux process listing, inspection, and safe termination service."""

from __future__ import annotations

import os
import signal
import threading
from datetime import datetime, timezone
from typing import Any

import psutil

from backend.utils.security import is_protected_process

_proc_cache_lock = threading.Lock()
_proc_cache: dict[tuple[int, float], psutil.Process] = {}


def _get_cached_process(proc: psutil.Process, create_time: float) -> psutil.Process:
    key = (proc.pid, create_time)
    with _proc_cache_lock:
        if key not in _proc_cache:
            # Prime cpu_percent baseline for this Process instance
            try:
                proc.cpu_percent(interval=None)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            _proc_cache[key] = proc
        return _proc_cache[key]


def _prune_cache(active_keys: set[tuple[int, float]]) -> None:
    with _proc_cache_lock:
        stale = [k for k in _proc_cache if k not in active_keys]
        for k in stale:
            _proc_cache.pop(k, None)


def list_processes(
    search: str = "",
    status_filter: str = "",
    sort_by: str = "cpu",
    order: str = "desc",
    limit: int = 100,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    active_keys: set[tuple[int, float]] = set()
    status_counts: dict[str, int] = {
        "total": 0,
        "running": 0,
        "sleeping": 0,
        "idle": 0,
        "stopped": 0,
        "zombie": 0,
        "other": 0,
    }

    for proc in psutil.process_iter(
        ["pid", "name", "username", "memory_percent", "status", "create_time", "num_threads"]
    ):
        try:
            info = proc.info
            pid = int(info["pid"])
            ctime = float(info.get("create_time") or 0.0)
            active_keys.add((pid, ctime))

            cached = _get_cached_process(proc, ctime)
            try:
                cpu_pct = round(float(cached.cpu_percent(interval=None)), 2)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                cpu_pct = 0.0

            mem_pct = round(float(info.get("memory_percent") or 0.0), 2)
            status = str(info.get("status") or "unknown").lower()
            name = str(info.get("name") or "unknown")
            username = str(info.get("username") or "system")

            status_counts["total"] += 1
            if status in status_counts:
                status_counts[status] += 1
            else:
                status_counts["other"] += 1

            protected, prot_reason = is_protected_process(pid, name)
            start_iso = (
                datetime.fromtimestamp(ctime, tz=timezone.utc).isoformat()
                if ctime > 0
                else None
            )

            rows.append({
                "pid": pid,
                "name": name,
                "username": username,
                "cpu_percent": cpu_pct,
                "memory_percent": mem_pct,
                "status": status,
                "num_threads": int(info.get("num_threads") or 1),
                "start_time": start_iso,
                "protected": protected,
                "protected_reason": prot_reason,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    _prune_cache(active_keys)

    top_cpu = sorted(rows, key=lambda r: r["cpu_percent"], reverse=True)[:5]
    top_memory = sorted(rows, key=lambda r: r["memory_percent"], reverse=True)[:5]

    filtered = rows
    if search.strip():
        needle = search.strip().lower()
        filtered = [
            r
            for r in filtered
            if needle in r["name"].lower()
            or needle in r["username"].lower()
            or needle in str(r["pid"])
        ]

    if status_filter.strip() and status_filter.strip().lower() != "all":
        sf = status_filter.strip().lower()
        filtered = [r for r in filtered if r["status"] == sf]

    sort_map = {
        "pid": lambda r: r["pid"],
        "name": lambda r: r["name"].lower(),
        "username": lambda r: r["username"].lower(),
        "cpu": lambda r: r["cpu_percent"],
        "memory": lambda r: r["memory_percent"],
        "status": lambda r: r["status"],
        "start_time": lambda r: r["start_time"] or "",
    }
    key_fn = sort_map.get(sort_by.lower(), sort_map["cpu"])
    reverse = order.lower() != "asc"
    filtered.sort(key=key_fn, reverse=reverse)

    return {
        "processes": filtered[: max(1, min(limit, 500))],
        "filtered_count": len(filtered),
        "summary": status_counts,
        "top_cpu": top_cpu,
        "top_memory": top_memory,
    }


def get_process_detail(pid: int) -> dict[str, Any]:
    if pid <= 0:
        raise ValueError("PID must be a positive integer.")
    try:
        proc = psutil.Process(pid)
        with proc.oneshot():
            name = proc.name()
            status = proc.status()
            username = proc.username()
            ppid = proc.ppid()
            ctime = proc.create_time()
            mem_info = proc.memory_info()
            mem_pct = round(float(proc.memory_percent()), 2)
            num_threads = proc.num_threads()
            try:
                cmdline = " ".join(proc.cmdline()) or name
            except (psutil.AccessDenied, psutil.ZombieProcess):
                cmdline = "[Access Denied]"
            try:
                exe = proc.exe()
            except (psutil.AccessDenied, psutil.ZombieProcess):
                exe = "[Restricted]"
            try:
                open_files_count = len(proc.open_files())
            except (psutil.AccessDenied, psutil.ZombieProcess):
                open_files_count = None

        protected, prot_reason = is_protected_process(pid, name)
        return {
            "pid": pid,
            "ppid": ppid,
            "name": name,
            "username": username,
            "status": status,
            "cpu_percent": round(float(proc.cpu_percent(interval=None)), 2),
            "memory_percent": mem_pct,
            "memory_rss_mb": round(mem_info.rss / (1024 ** 2), 2),
            "memory_vms_mb": round(mem_info.vms / (1024 ** 2), 2),
            "num_threads": num_threads,
            "open_files_count": open_files_count,
            "cmdline": cmdline,
            "exe": exe,
            "start_time": datetime.fromtimestamp(ctime, tz=timezone.utc).isoformat()
            if ctime
            else None,
            "can_terminate": not protected,
            "protected_reason": prot_reason,
        }
    except psutil.NoSuchProcess as exc:
        raise LookupError(f"Process with PID {pid} was not found.") from exc
    except psutil.AccessDenied as exc:
        raise PermissionError(f"Insufficient permissions to inspect PID {pid}.") from exc


def terminate_process(pid: int, force: bool = False) -> dict[str, Any]:
    if pid <= 0:
        raise ValueError("PID must be a positive integer.")

    protected, prot_reason = is_protected_process(pid, "")
    if protected:
        raise PermissionError(prot_reason)

    try:
        proc = psutil.Process(pid)
        name = proc.name()
        proc_user = proc.username()
    except psutil.NoSuchProcess as exc:
        raise LookupError(f"Process PID {pid} does not exist.") from exc
    except psutil.AccessDenied as exc:
        raise PermissionError(f"Access denied inspecting PID {pid}.") from exc

    protected, prot_reason = is_protected_process(pid, name)
    if protected:
        raise PermissionError(prot_reason)

    current_uid = os.getuid() if hasattr(os, "getuid") else None
    if current_uid is not None and current_uid != 0:
        try:
            if proc.uids().real != current_uid:
                raise PermissionError(
                    f"Permission denied: PID {pid} ({name}) is owned by '{proc_user}', not the current service user."
                )
        except psutil.AccessDenied as exc:
            raise PermissionError(
                f"Access denied checking ownership for PID {pid}."
            ) from exc

    try:
        sig = signal.SIGKILL if force else signal.SIGTERM
        proc.send_signal(sig)
        return {
            "pid": pid,
            "name": name,
            "signal": "SIGKILL" if force else "SIGTERM",
            "message": f"Sent {'SIGKILL' if force else 'SIGTERM'} to process {name} (PID {pid}).",
        }
    except psutil.NoSuchProcess as exc:
        raise LookupError(f"Process PID {pid} terminated before signal delivery.") from exc
    except psutil.AccessDenied as exc:
        raise PermissionError(
            f"Operating system denied signal to PID {pid} ({name})."
        ) from exc
