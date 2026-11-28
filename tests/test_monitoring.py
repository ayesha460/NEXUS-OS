"""Tests for real Linux monitoring endpoints and services."""

from __future__ import annotations

from backend.services.monitoring_service import (
    get_cpu_metrics,
    get_disk_metrics,
    get_memory_metrics,
    get_network_metrics,
    get_system_info,
)


def test_cpu_monitoring_service_and_api(auth_client):
    client, _ = auth_client
    cpu = get_cpu_metrics()
    assert 0.0 <= cpu["usage_percent"] <= 100.0
    assert cpu["logical_cores"] >= 1
    assert isinstance(cpu["per_core"], list)

    res = client.get("/api/monitoring/cpu")
    assert res.status_code == 200
    data = res.get_json()
    assert "usage_percent" in data
    assert "per_core" in data


def test_ram_monitoring_service_and_api(auth_client):
    client, _ = auth_client
    mem = get_memory_metrics()
    assert mem["total_gb"] > 0
    assert 0.0 <= mem["usage_percent"] <= 100.0
    assert "swap" in mem

    res = client.get("/api/monitoring/memory")
    assert res.status_code == 200
    assert res.get_json()["total_gb"] > 0


def test_disk_monitoring_service_and_api(auth_client):
    client, _ = auth_client
    disk = get_disk_metrics()
    assert disk["total_gb"] > 0
    assert 0.0 <= disk["usage_percent"] <= 100.0

    res = client.get("/api/monitoring/disk")
    assert res.status_code == 200
    assert "partitions" in res.get_json()


def test_network_monitoring_service_and_api(auth_client):
    client, _ = auth_client
    net = get_network_metrics()
    assert net["bytes_sent"] >= 0
    assert net["bytes_recv"] >= 0
    assert isinstance(net["interfaces"], list)

    res = client.get("/api/monitoring/network")
    assert res.status_code == 200
    assert "upload_kbps" in res.get_json()


def test_system_info_endpoint(auth_client):
    client, _ = auth_client
    info = get_system_info()
    assert info["os"] == "Linux"
    assert info["logical_cores"] >= 1

    res = client.get("/api/system/info")
    assert res.status_code == 200
    assert res.get_json()["hostname"]
