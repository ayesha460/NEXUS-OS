"""Real-time Linux system monitoring service using psutil and /proc interfaces."""

from __future__ import annotations

import logging
import os
import platform
import socket
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil

from backend.models.metrics import (
    insert_metric_sample,
    insert_process_snapshots,
    prune_old_metrics,
)
from backend.utils.helpers import bytes_to_gb, bytes_to_mb, format_uptime, utc_now_iso

logger = logging.getLogger("nexus_os.monitoring")

_net_lock = threading.Lock()
_last_net_sample: tuple[float, int, int] | None = None
_cpu_warmed = False


def _ensure_cpu_warmed() -> None:
    global _cpu_warmed
    if not _cpu_warmed:
        psutil.cpu_percent(interval=0.1)
        psutil.cpu_percent(interval=None, percpu=True)
        _cpu_warmed = True


def _read_os_release() -> dict[str, str]:
    info: dict[str, str] = {}
    os_release = Path("/etc/os-release")
    if os_release.exists():
        for line in os_release.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, val = line.split("=", 1)
                info[key.strip()] = val.strip().strip('"')
    return info


def _read_cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.lower().startswith("model name"):
                _, val = line.split(":", 1)
                return val.strip()
    return platform.processor() or "x86_64 / Virtualized Processor"


def get_cpu_metrics() -> dict[str, Any]:
    _ensure_cpu_warmed()
    overall = round(float(psutil.cpu_percent(interval=None)), 2)
    per_core = [
        round(float(v), 2) for v in psutil.cpu_percent(interval=None, percpu=True)
    ]

    freq_info: dict[str, Any] = {
        "available": False,
        "current_mhz": None,
        "min_mhz": None,
        "max_mhz": None,
    }
    try:
        freq = psutil.cpu_freq()
        if freq is not None and freq.current:
            freq_info = {
                "available": True,
                "current_mhz": round(float(freq.current), 1),
                "min_mhz": round(float(freq.min), 1) if freq.min else None,
                "max_mhz": round(float(freq.max), 1) if freq.max else None,
            }
    except Exception:
        pass

    load_avg = None
    try:
        la = os.getloadavg()
        load_avg = [round(x, 2) for x in la]
    except (AttributeError, OSError):
        load_avg = None

    return {
        "usage_percent": overall,
        "per_core": per_core,
        "logical_cores": psutil.cpu_count(logical=True) or len(per_core),
        "physical_cores": psutil.cpu_count(logical=False),
        "frequency": freq_info,
        "load_average": load_avg,
        "timestamp": utc_now_iso(),
    }


def get_memory_metrics() -> dict[str, Any]:
    vm = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "total_gb": bytes_to_gb(vm.total),
        "used_gb": bytes_to_gb(vm.used),
        "available_gb": bytes_to_gb(vm.available),
        "free_gb": bytes_to_gb(vm.free),
        "usage_percent": round(float(vm.percent), 2),
        "buffers_gb": bytes_to_gb(getattr(vm, "buffers", 0)),
        "cached_gb": bytes_to_gb(getattr(vm, "cached", 0)),
        "swap": {
            "total_gb": bytes_to_gb(swap.total),
            "used_gb": bytes_to_gb(swap.used),
            "free_gb": bytes_to_gb(swap.free),
            "usage_percent": round(float(swap.percent), 2),
        },
        "timestamp": utc_now_iso(),
    }


def get_disk_metrics() -> dict[str, Any]:
    root = psutil.disk_usage("/")
    partitions: list[dict[str, Any]] = []
    seen_mounts: set[str] = set()
    for part in psutil.disk_partitions(all=False):
        if part.mountpoint in seen_mounts:
            continue
        if part.fstype in ("squashfs", "tmpfs", "devtmpfs"):
            continue
        seen_mounts.add(part.mountpoint)
        try:
            usage = psutil.disk_usage(part.mountpoint)
            partitions.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total_gb": bytes_to_gb(usage.total),
                "used_gb": bytes_to_gb(usage.used),
                "free_gb": bytes_to_gb(usage.free),
                "usage_percent": round(float(usage.percent), 2),
            })
        except (PermissionError, OSError):
            continue

    io_stats: dict[str, Any] = {"available": False}
    try:
        io = psutil.disk_io_counters()
        if io is not None:
            io_stats = {
                "available": True,
                "read_count": int(io.read_count),
                "write_count": int(io.write_count),
                "read_mb": bytes_to_mb(io.read_bytes),
                "write_mb": bytes_to_mb(io.write_bytes),
            }
    except Exception:
        pass

    return {
        "total_gb": bytes_to_gb(root.total),
        "used_gb": bytes_to_gb(root.used),
        "available_gb": bytes_to_gb(root.free),
        "usage_percent": round(float(root.percent), 2),
        "partitions": partitions[:10],
        "io": io_stats,
        "timestamp": utc_now_iso(),
    }


def get_network_metrics() -> dict[str, Any]:
    global _last_net_sample
    counters = psutil.net_io_counters()
    now = time.monotonic()

    upload_kbps = 0.0
    download_kbps = 0.0
    if counters is not None:
        with _net_lock:
            if _last_net_sample is not None:
                prev_t, prev_sent, prev_recv = _last_net_sample
                dt = max(0.2, now - prev_t)
                upload_kbps = max(
                    0.0, round(((counters.bytes_sent - prev_sent) / 1024.0) / dt, 2)
                )
                download_kbps = max(
                    0.0, round(((counters.bytes_recv - prev_recv) / 1024.0) / dt, 2)
                )
            _last_net_sample = (now, counters.bytes_sent, counters.bytes_recv)

    interfaces: list[dict[str, Any]] = []
    per_nic = psutil.net_io_counters(pernic=True) or {}
    if_addrs = psutil.net_if_addrs() or {}
    if_stats = psutil.net_if_stats() or {}

    for name, nic_io in per_nic.items():
        ipv4 = next(
            (a.address for a in if_addrs.get(name, []) if a.family == socket.AF_INET),
            None,
        )
        stat = if_stats.get(name)
        interfaces.append({
            "name": name,
            "is_up": bool(stat.isup) if stat else True,
            "speed_mbps": int(stat.speed) if stat and stat.speed else None,
            "ipv4": ipv4 or "N/A",
            "bytes_sent_mb": bytes_to_mb(nic_io.bytes_sent),
            "bytes_recv_mb": bytes_to_mb(nic_io.bytes_recv),
            "packets_sent": int(nic_io.packets_sent),
            "packets_recv": int(nic_io.packets_recv),
        })

    return {
        "bytes_sent": int(counters.bytes_sent) if counters else 0,
        "bytes_recv": int(counters.bytes_recv) if counters else 0,
        "sent_mb": bytes_to_mb(counters.bytes_sent) if counters else 0.0,
        "recv_mb": bytes_to_mb(counters.bytes_recv) if counters else 0.0,
        "upload_kbps": upload_kbps,
        "download_kbps": download_kbps,
        "interfaces": interfaces,
        "timestamp": utc_now_iso(),
    }


def get_system_info() -> dict[str, Any]:
    uname = platform.uname()
    os_rel = _read_os_release()
    boot_ts = psutil.boot_time()
    uptime_sec = max(0.0, time.time() - boot_ts)
    vm = psutil.virtual_memory()
    disk = get_disk_metrics()
    net = get_network_metrics()
    cpu = get_cpu_metrics()

    distro_name = (
        os_rel.get("PRETTY_NAME")
        or f"{uname.system} {uname.release}"
    )
    is_wsl = "microsoft" in uname.release.lower() or "wsl" in uname.release.lower()

    return {
        "hostname": uname.node or socket.gethostname(),
        "os": uname.system,
        "distribution": distro_name,
        "kernel_version": uname.release,
        "platform": platform.platform(),
        "architecture": uname.machine,
        "processor": _read_cpu_model(),
        "is_wsl2": is_wsl,
        "logical_cores": cpu["logical_cores"],
        "physical_cores": cpu["physical_cores"],
        "cpu_freq_mhz": cpu["frequency"]["current_mhz"],
        "total_ram_gb": bytes_to_gb(vm.total),
        "boot_time": datetime.fromtimestamp(boot_ts, tz=timezone.utc).isoformat(),
        "uptime_seconds": round(uptime_sec, 1),
        "uptime_formatted": format_uptime(uptime_sec),
        "disks": disk["partitions"],
        "network_interfaces": net["interfaces"],
        "timestamp": utc_now_iso(),
    }


def collect_snapshot() -> dict[str, Any]:
    cpu = get_cpu_metrics()
    mem = get_memory_metrics()
    disk = get_disk_metrics()
    net = get_network_metrics()
    proc_count = len(psutil.pids())
    boot_ts = psutil.boot_time()
    uptime_sec = max(0.0, time.time() - boot_ts)

    return {
        "timestamp": utc_now_iso(),
        "cpu": cpu,
        "memory": mem,
        "disk": disk,
        "network": net,
        "process_count": proc_count,
        "uptime_seconds": round(uptime_sec, 1),
        "uptime_formatted": format_uptime(uptime_sec),
        "system": {
            "hostname": platform.node(),
            "os": platform.system(),
            "kernel": platform.release(),
            "platform": platform.platform(),
        },
    }


class MetricsSampler:
    """Daemon thread that periodically persists real metrics to SQLite and evaluates insights."""

    def __init__(
        self,
        db_path: Path,
        interval_sec: int = 5,
        retention_days: int = 7,
        cpu_threshold: float = 85.0,
        memory_threshold: float = 85.0,
        disk_threshold: float = 90.0,
    ) -> None:
        self.db_path = db_path
        self.interval_sec = max(2, interval_sec)
        self.retention_days = max(1, retention_days)
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.disk_threshold = disk_threshold
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._cycle = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name="nexus-metrics-sampler", daemon=True
        )
        self._thread.start()
        logger.info("MetricsSampler started (interval=%ss)", self.interval_sec)

    def stop(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
            logger.info("MetricsSampler stopped cleanly")

    def sample_once(self) -> dict[str, Any]:
        from backend.services.insights_service import evaluate_and_record_alerts
        from backend.services.process_service import list_processes

        snap = collect_snapshot()
        ts = snap["timestamp"]
        insert_metric_sample(
            {
                "timestamp": ts,
                "cpu_percent": snap["cpu"]["usage_percent"],
                "memory_percent": snap["memory"]["usage_percent"],
                "memory_used_gb": snap["memory"]["used_gb"],
                "memory_total_gb": snap["memory"]["total_gb"],
                "disk_percent": snap["disk"]["usage_percent"],
                "disk_used_gb": snap["disk"]["used_gb"],
                "disk_total_gb": snap["disk"]["total_gb"],
                "net_sent_kbps": snap["network"]["upload_kbps"],
                "net_recv_kbps": snap["network"]["download_kbps"],
                "net_bytes_sent": snap["network"]["bytes_sent"],
                "net_bytes_recv": snap["network"]["bytes_recv"],
                "process_count": snap["process_count"],
            },
            db_path=self.db_path,
        )

        # Save top 5 CPU/RAM processes periodically
        proc_data = list_processes(sort_by="cpu", limit=10)
        insert_process_snapshots(
            ts, proc_data["processes"][:5], db_path=self.db_path
        )

        evaluate_and_record_alerts(
            latest_sample={
                "timestamp": ts,
                "cpu_percent": snap["cpu"]["usage_percent"],
                "memory_percent": snap["memory"]["usage_percent"],
                "disk_percent": snap["disk"]["usage_percent"],
            },
            cpu_threshold=self.cpu_threshold,
            memory_threshold=self.memory_threshold,
            disk_threshold=self.disk_threshold,
            db_path=self.db_path,
        )

        self._cycle += 1
        if self._cycle % 360 == 0:
            prune_old_metrics(self.retention_days, db_path=self.db_path)

        return snap

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.sample_once()
            except Exception as exc:
                logger.warning("Sampler cycle failed: %s", exc)
            self._stop_event.wait(self.interval_sec)
