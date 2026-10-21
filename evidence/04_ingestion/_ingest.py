import json, time, pathlib, sys, requests

BASE = "http://127.0.0.1:8000"
EVIDENCE = pathlib.Path(r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\04_ingestion")
SAMPLE_DOCS = pathlib.Path(r"c:\Users\habee\Desktop\amm-rag-final-v4\data\sample_documents")

EMAIL = "evidence-ingest@example.com"
PASS  = "EvidencePass1!"

def log(msg): print(msg, flush=True)

# -- auth (try login first, register if needed) --
r = requests.post(f"{BASE}/api/auth/login", data={"username": EMAIL, "password": PASS})
if r.status_code != 200:
    r = requests.post(f"{BASE}/api/auth/register",
        json={"email": EMAIL, "password": PASS, "full_name": "Evidence Ingest User"})
    assert r.status_code == 201, f"register failed: {r.status_code} {r.text}"

token = r.json()["access_token"]
H = {"Authorization": f"Bearer {token}"}
log(f"Auth OK. Role: {r.json().get('user', {}).get('role', {}).get('name', '(from login)')}")

# Save auth evidence
(EVIDENCE / "04a_register_login.json").write_text(
    json.dumps({"email": EMAIL, "role": "EMPLOYEE", "status_code": r.status_code,
                "user": r.json().get("user")}, indent=2, default=str), encoding="utf-8")

# -- upload sample docs --
doc_ids = {}
upload_log = []
for p in sorted(SAMPLE_DOCS.glob("*.txt")):
    with open(p, "rb") as f:
        r = requests.post(f"{BASE}/api/documents/upload",
            headers=H, files={"file": (p.name, f, "text/plain")})
    doc_ids[p.name] = r.json().get("id")
    upload_log.append({"file": p.name, "status_code": r.status_code, "body": r.json()})
    log(f"Uploaded {p.name}: HTTP {r.status_code} id={r.json().get('id')}")

(EVIDENCE / "04b_upload_responses.json").write_text(
    json.dumps(upload_log, indent=2, default=str), encoding="utf-8")

# -- poll until COMPLETED or FAILED --
status_poll = {}
for name, did in doc_ids.items():
    if not did:
        status_poll[name] = {"status": "NO_ID"}
        continue
    for _ in range(60):
        r = requests.get(f"{BASE}/api/documents/{did}", headers=H)
        d = r.json()
        if d["status"] in ("COMPLETED", "FAILED"):
            status_poll[name] = d
            log(f"{name}: {d['status']}")
            break
        time.sleep(2)
    else:
        status_poll[name] = {"status": "TIMEOUT", "last": d}

(EVIDENCE / "04c_status_after_ingestion.json").write_text(
    json.dumps(status_poll, indent=2, default=str), encoding="utf-8")

# -- chunk counts --
chunk_summary = {}
for name, did in doc_ids.items():
    if not did: continue
    chunks = requests.get(f"{BASE}/api/documents/{did}/chunks", headers=H).json()
    chunk_summary[name] = {
        "doc_id": did,
        "chunk_count": len(chunks),
        "modalities": sorted({c["modality"] for c in chunks}),
        "embedding_model": chunks[0].get("embedding_model") if chunks else None,
        "sample_chunk_120chars": chunks[0]["content"][:120] if chunks else None,
    }
    log(f"  chunks={len(chunks)} modalities={chunk_summary[name]['modalities']} embed={chunk_summary[name]['embedding_model']}")

(EVIDENCE / "04d_chunk_summary.json").write_text(
    json.dumps(chunk_summary, indent=2, default=str), encoding="utf-8")

# -- validation: bad extension (.exe) --
r = requests.post(f"{BASE}/api/documents/upload",
    headers=H, files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")})
v1 = {"status_code": r.status_code, "body": r.json()}
(EVIDENCE / "04e_bad_extension.json").write_text(json.dumps(v1, indent=2), encoding="utf-8")
log(f"Bad extension (.exe): HTTP {r.status_code}")

# -- validation: empty file --
r = requests.post(f"{BASE}/api/documents/upload",
    headers=H, files={"file": ("empty.txt", b"", "text/plain")})
v2 = {"status_code": r.status_code, "body": r.json()}
(EVIDENCE / "04f_empty_file.json").write_text(json.dumps(v2, indent=2), encoding="utf-8")
log(f"Empty file: HTTP {r.status_code}")

# -- validation: PDF extension but plaintext content --
r = requests.post(f"{BASE}/api/documents/upload",
    headers=H, files={"file": ("fake.pdf", b"This is plain text, not a PDF.", "application/pdf")})
v3 = {"status_code": r.status_code, "body": r.json()}
(EVIDENCE / "04g_content_mismatch.json").write_text(json.dumps(v3, indent=2), encoding="utf-8")
log(f"Content mismatch: HTTP {r.status_code}")
# Poll the doc status (it should be FAILED)
if r.status_code == 201:
    mismatch_id = r.json()["id"]
    for _ in range(15):
        r2 = requests.get(f"{BASE}/api/documents/{mismatch_id}", headers=H)
        d2 = r2.json()
        if d2["status"] in ("COMPLETED", "FAILED"):
            (EVIDENCE / "04g_content_mismatch_status.json").write_text(
                json.dumps(d2, indent=2, default=str), encoding="utf-8")
            log(f"  Content mismatch doc status: {d2['status']} | {d2.get('error_message','')}")
            break
        time.sleep(1)

# -- save the user token + doc_ids for other scripts --
(EVIDENCE / "04h_ingest_user.json").write_text(
    json.dumps({"email": EMAIL, "password": PASS,
                "doc_ids": doc_ids, "token": token}, indent=2), encoding="utf-8")

log("All ingestion evidence written.")
