#!/usr/bin/env python3
"""End-to-end integration test for NEXUS OS 2.0"""
import subprocess
import time
import requests
import json
import sys

BASE = "http://localhost:5000"
session = requests.Session()

def check(label, resp, expected_status=200):
    ok = resp.status_code == expected_status
    sym = "✓" if ok else "✗"
    print(f"  {sym} [{resp.status_code}] {label}")
    if not ok:
        print(f"    Body: {resp.text[:300]}")
    return ok

def main():
    print("=== NEXUS OS 2.0 End-to-End Test ===\n")
    
    # 1. Health
    print("1. Health Check")
    r = session.get(f"{BASE}/api/health")
    check("GET /api/health", r)
    
    # 2. Landing page
    print("\n2. Public Pages")
    r = session.get(f"{BASE}/")
    check("GET / (landing page)", r)
    r = session.get(f"{BASE}/login")
    check("GET /login", r)
    r = session.get(f"{BASE}/register")
    check("GET /register", r)
    
    # 3. Protected routes redirect
    r = session.get(f"{BASE}/app/dashboard", allow_redirects=False)
    check("GET /app/dashboard (unauthenticated → 302)", r, 302)
    
    # 4. CSRF token
    print("\n3. Auth Flow")
    r = session.get(f"{BASE}/api/auth/csrf-token")
    check("GET /api/auth/csrf-token", r)
    csrf = r.json().get("csrf_token", "")
    print(f"    CSRF token: {csrf[:20]}...")
    
    # 5. Register
    r = session.post(f"{BASE}/api/auth/register",
        json={"username": "admin", "email": "admin@nexus.local",
              "password": "Admin1234", "full_name": "Admin User"},
        headers={"X-CSRF-Token": csrf})
    reg_ok = r.status_code in (200, 201, 409)  # 409 = already exists
    sym = "✓" if reg_ok else "✗"
    print(f"  {sym} [{r.status_code}] POST /api/auth/register")
    if r.status_code == 409:
        print("    (admin user already exists)")
    elif not reg_ok:
        print(f"    Body: {r.text[:300]}")
    
    # 6. Login
    r = session.post(f"{BASE}/api/auth/login",
        json={"username": "admin", "password": "Admin1234"},
        headers={"X-CSRF-Token": csrf})
    check("POST /api/auth/login", r)
    
    # 7. Authenticated routes
    print("\n4. Authenticated API Endpoints")
    endpoints = [
        ("GET", "/api/auth/me"),
        ("GET", "/api/monitoring/all"),
        ("GET", "/api/monitoring/cpu"),
        ("GET", "/api/monitoring/memory"),
        ("GET", "/api/monitoring/disk"),
        ("GET", "/api/monitoring/network"),
        ("GET", "/api/processes"),
        ("GET", "/api/system/info"),
        ("GET", "/api/system/overview"),
        ("GET", "/api/analytics/history"),
        ("GET", "/api/analytics/summary"),
        ("GET", "/api/insights"),
        ("GET", "/api/settings"),
    ]
    all_ok = True
    for method, path in endpoints:
        r = session.request(method, f"{BASE}{path}")
        ok = check(f"{method} {path}", r)
        if not ok:
            all_ok = False
    
    # 8. App pages
    print("\n5. App Pages (HTML)")
    pages = ["dashboard", "monitoring", "processes", "scheduling",
             "memory", "deadlock", "filesystem", "analytics",
             "insights", "system", "reports", "settings"]
    for page in pages:
        r = session.get(f"{BASE}/app/{page}")
        check(f"GET /app/{page}", r)
    
    # 9. Algorithm endpoints
    print("\n6. Algorithm Endpoints")
    processes = [
        {"pid": 1, "arrival_time": 0, "burst_time": 5, "priority": 2},
        {"pid": 2, "arrival_time": 2, "burst_time": 3, "priority": 1},
        {"pid": 3, "arrival_time": 4, "burst_time": 1, "priority": 3},
    ]
    for algo in ["fcfs", "sjf", "srtf", "priority", "priority_preemptive", "round_robin"]:
        payload = {"algorithm": algo, "processes": processes, "time_quantum": 2}
        r = session.post(f"{BASE}/api/scheduling/run",
                        json=payload, headers={"X-CSRF-Token": csrf})
        check(f"POST /api/scheduling/run ({algo})", r)
    
    r = session.post(f"{BASE}/api/scheduling/compare",
                    json={"processes": processes, "time_quantum": 2},
                    headers={"X-CSRF-Token": csrf})
    check("POST /api/scheduling/compare", r)
    
    # Memory
    r = session.post(f"{BASE}/api/memory/paging",
                    json={"page_size": 256, "process_size": 1024, "virtual_address": 300},
                    headers={"X-CSRF-Token": csrf})
    check("POST /api/memory/paging", r)
    
    r = session.post(f"{BASE}/api/memory/replacement",
                    json={"algorithm": "fifo", "frames": 3, "page_string": [1,2,3,4,1,2,5]},
                    headers={"X-CSRF-Token": csrf})
    check("POST /api/memory/replacement (fifo)", r)
    
    r = session.post(f"{BASE}/api/memory/allocation",
                    json={"algorithm": "first_fit", "memory_blocks": [100,200,300], "processes": [150,250]},
                    headers={"X-CSRF-Token": csrf})
    check("POST /api/memory/allocation", r)
    
    # Deadlock
    r = session.post(f"{BASE}/api/deadlock/safety",
                    json={"allocation": [[0,1,0],[2,0,0],[3,0,2]], 
                          "max_demand": [[7,5,3],[3,2,2],[9,0,2]],
                          "available": [3,3,2]},
                    headers={"X-CSRF-Token": csrf})
    check("POST /api/deadlock/safety", r)
    
    # 10. Logout
    print("\n7. Logout")
    r = session.post(f"{BASE}/api/auth/logout", headers={"X-CSRF-Token": csrf})
    check("POST /api/auth/logout", r)
    
    r = session.get(f"{BASE}/api/monitoring/all")
    check("GET /api/monitoring/all after logout (→ 401)", r, 401)
    
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    main()
