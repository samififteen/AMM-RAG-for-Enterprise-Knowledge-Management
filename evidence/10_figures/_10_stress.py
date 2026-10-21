"""
10_figures/_10_stress.py — Figure 3 data source.

CMD (project root): backend/.venv/Scripts/python.exe evidence/10_figures/_10_stress.py
Requires: backend uvicorn on :8000, Postgres up (docker).

Runs 25 CONCURRENT GET /api/documents requests (a PostgreSQL-backed list
endpoint) against the live API with a freshly-logged-in JWT, measures each
round-trip latency, and writes:
    evidence/10_figures/10a_db_stress.json   (raw per-request results)

No token or password is written to disk — the login happens in-memory.
Nothing is mocked: every row below is one real HTTP round trip.
"""
import json
import pathlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = "http://127.0.0.1:8000"
EMAIL = "evidence-ingest@example.com"
PASSWORD = "EvidencePass1!"
N = 25
OUT = pathlib.Path(__file__).parent / "10a_db_stress.json"

# login (in-memory token; never persisted).
# The endpoint is OAuth2PasswordRequestForm: form-encoded `username`+`password`.
r = httpx.post(f"{BASE}/api/auth/login", data={"username": EMAIL, "password": PASSWORD}, timeout=30)
r.raise_for_status()
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

results = []
lock = threading.Lock()


def one(i: int) -> dict:
    t0 = time.perf_counter()
    resp = httpx.get(f"{BASE}/api/documents", headers=headers, timeout=60)
    ms = (time.perf_counter() - t0) * 1000
    row = {"id": i, "status": resp.status_code, "latency_ms": round(ms, 1)}
    with lock:
        results.append(row)
    return row


t_start = time.perf_counter()
with ThreadPoolExecutor(max_workers=N) as ex:
    list(ex.map(one, range(N)))
wall = time.perf_counter() - t_start

results.sort(key=lambda r: r["id"])
lat = [r["latency_ms"] for r in results]
ok = sum(1 for r in results if r["status"] == 200)

payload = {
    "cmd": "backend/.venv/Scripts/python.exe evidence/10_figures/_10_stress.py",
    "endpoint": "GET /api/documents (PostgreSQL-backed, JWT auth)",
    "concurrent_requests": N,
    "requests_succeeded": ok,
    "requests_failed": N - ok,
    "avg_latency_ms": round(sum(lat) / len(lat), 1),
    "min_latency_ms": min(lat),
    "peak_latency_ms": max(lat),
    "wall_clock_s": round(wall, 2),
    "results": results,
}
OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in payload.items() if k != "results"}, indent=2))
print(f"written: {OUT}")
