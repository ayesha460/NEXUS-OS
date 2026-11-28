#!/usr/bin/env python3
"""Full integration test with fresh session per test group."""
import requests
import json
import sys

BASE = "http://localhost:5000"

def new_session(username="admin", password="Admin1234"):
    s = requests.Session()
    r = s.get(f"{BASE}/api/auth/csrf-token")
    csrf = r.json()["csrf_token"]
    # Try login (might need register first)
    login_res = s.post(f"{BASE}/api/auth/login",
        json={"identifier": username, "password": password},
        headers={"X-CSRF-Token": csrf})
    if login_res.status_code == 401:
        # Register
        s2 = requests.Session()
        r2 = s2.get(f"{BASE}/api/auth/csrf-token")
        csrf2 = r2.json()["csrf_token"]
        s2.post(f"{BASE}/api/auth/register",
            json={"username": username, "email": f"{username}@nexus.local",
                  "password": password, "full_name": "Admin User"},
            headers={"X-CSRF-Token": csrf2})
        # Login on new session
        s3 = requests.Session()
        r3 = s3.get(f"{BASE}/api/auth/csrf-token")
        csrf3 = r3.json()["csrf_token"]
        s3.post(f"{BASE}/api/auth/login",
            json={"identifier": username, "password": password},
            headers={"X-CSRF-Token": csrf3})
        return s3, csrf3
    return s, csrf

def check(label, resp, expected=200):
    ok = resp.status_code == expected
    print(f"  {'✓' if ok else '✗'} [{resp.status_code}] {label}")
    if not ok:
        try:
            print(f"    {resp.json()}")
        except:
            print(f"    {resp.text[:200]}")
    return ok

session, csrf = new_session()

print("=== Full API Integration Test ===\n")
all_pass = True

print("1. Scheduling Algorithms")
procs = [
    {"pid": "P1", "arrival": 0, "burst": 6, "priority": 2},
    {"pid": "P2", "arrival": 1, "burst": 4, "priority": 1},
    {"pid": "P3", "arrival": 2, "burst": 8, "priority": 4},
]
for algo in ["fcfs", "sjf", "srtf", "priority", "priority_preemptive", "round_robin"]:
    r = session.post(f"{BASE}/api/scheduling/run",
        json={"algorithm": algo, "processes": procs, "quantum": 2},
        headers={"X-CSRF-Token": csrf})
    all_pass &= check(f"POST /api/scheduling/run ({algo})", r)

r = session.post(f"{BASE}/api/scheduling/compare",
    json={"processes": procs, "quantum": 2},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/scheduling/compare", r)

print("\n2. Memory Algorithms")
r = session.post(f"{BASE}/api/memory/paging",
    json={"logical_address": 300, "page_size": 256, "num_frames": 8},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/memory/paging", r)

r = session.post(f"{BASE}/api/memory/replacement",
    json={"algorithm": "fifo", "reference_string": [1,2,3,4,1,2,5,1,2,3,4,5], "frames": 3, "compare": True},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/memory/replacement", r)
if r.ok:
    d = r.json()
    print(f"    fifo faults={d['primary']['page_faults']}, comparisons={len(d.get('comparisons', []))}")

r = session.post(f"{BASE}/api/memory/allocation",
    json={"strategy": "first_fit", "blocks": [100, 500, 200, 300, 600], "processes": [212, 417, 112, 426], "compare": True},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/memory/allocation", r)

print("\n3. Deadlock Banker's")
r = session.post(f"{BASE}/api/deadlock/safety",
    json={"available": [3,3,2],
          "allocation": [[0,1,0],[2,0,0],[3,0,2],[2,1,1],[0,0,2]],
          "maximum": [[7,5,3],[3,2,2],[9,0,2],[2,2,2],[4,3,3]]},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/deadlock/safety (safe)", r)
if r.ok:
    d = r.json()
    print(f"    is_safe={d['is_safe']}, safe_sequence={d.get('safe_sequence','N/A')}")

r = session.post(f"{BASE}/api/deadlock/request",
    json={"process_index": 1, "request": [1,0,2],
          "available": [3,3,2],
          "allocation": [[0,1,0],[2,0,0],[3,0,2],[2,1,1],[0,0,2]],
          "maximum": [[7,5,3],[3,2,2],[9,0,2],[2,2,2],[4,3,3]]},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/deadlock/request", r)

print("\n4. File System")
r = session.post(f"{BASE}/api/files",
    json={"path": "test_file.txt", "content": "Hello NEXUS OS 2.0"},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("POST /api/files (create)", r, 201)

r = session.get(f"{BASE}/api/files?path=test_file.txt")
all_pass &= check("GET /api/files (read)", r)

r = session.put(f"{BASE}/api/files",
    json={"path": "test_file.txt", "content": "Updated content"},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("PUT /api/files (update)", r)

r = session.delete(f"{BASE}/api/files",
    json={"path": "test_file.txt"},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("DELETE /api/files", r)

print("\n5. Reports")
for rtype in ["health", "resources", "processes", "history"]:
    r = session.get(f"{BASE}/api/reports?type={rtype}&format=json")
    all_pass &= check(f"GET /api/reports?type={rtype}", r)

print("\n6. Analytics & Insights")
r = session.get(f"{BASE}/api/analytics/history?range=1h")
all_pass &= check("GET /api/analytics/history?range=1h", r)
r = session.get(f"{BASE}/api/analytics/summary?range=24h")
all_pass &= check("GET /api/analytics/summary?range=24h", r)
r = session.get(f"{BASE}/api/insights")
all_pass &= check("GET /api/insights", r)

print("\n7. Settings")
r = session.get(f"{BASE}/api/settings")
all_pass &= check("GET /api/settings", r)
r = session.put(f"{BASE}/api/settings",
    json={"cpu_threshold": 90, "memory_threshold": 85, "disk_threshold": 92},
    headers={"X-CSRF-Token": csrf})
all_pass &= check("PUT /api/settings", r)

print("\n8. Process Listing")
r = session.get(f"{BASE}/api/processes?sort=cpu&limit=10")
all_pass &= check("GET /api/processes?sort=cpu", r)
if r.ok:
    d = r.json()
    print(f"    total={d['summary']['total']}, top_cpu={d['top_cpu'][0]['name'] if d['top_cpu'] else 'N/A'}")

print(f"\n=== {'ALL PASSED' if all_pass else 'SOME FAILED'} ===")
sys.exit(0 if all_pass else 1)
