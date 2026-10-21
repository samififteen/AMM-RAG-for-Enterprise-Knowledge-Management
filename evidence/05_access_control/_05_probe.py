"""05 probe: (1) full JSON of the after-grant chat (the first run stored only
truncated fields and the answer came back empty — capture the truth);
(2) Qdrant allowed_roles proof using a REAL payload filter (the first run
post-filtered a 100-point scroll, which missed the document's points).
Grant is revoked at the end, leaving state clean.
"""
import json
import os
import pathlib
import subprocess

import requests
from qdrant_client import QdrantClient, models

BASE = "http://127.0.0.1:8000"
ROOT = pathlib.Path(__file__).resolve().parent
DOC = "4fbf44ea-fc5e-48ab-9a3b-a134748834ca"  # hr_leave_policy.txt


def pg(sql):
    env = dict(os.environ, PGPASSWORD="postgres")
    r = subprocess.run(f'psql -U postgres -h 127.0.0.1 -p 5433 -d amm_rag -tAc "{sql}"',
                       shell=True, capture_output=True, text=True, env=env)
    return (r.stdout + r.stderr).strip()


def login(email, pw):
    r = requests.post(f"{BASE}/api/auth/login", data={"username": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def roles_payload(doc_id):
    qc = QdrantClient(url="http://localhost:6333")
    pts, _ = qc.scroll(
        "enterprise_knowledge", limit=5,
        scroll_filter=models.Filter(must=[models.FieldCondition(
            key="document_id", match=models.MatchValue(value=str(doc_id)))]),
        with_payload=True, with_vectors=False)
    return {"points_for_document": len(pts),
            "allowed_roles_values": sorted({tuple(p.payload.get("allowed_roles") or []) for p in pts}),
            "sample": [{"id": p.id, "payload": p.payload} for p in pts[:2]]}


HB = login("evidence-userb@example.com", "UserBPass1!")
HA = login("evidence-admin@example.com", "AdminPass1!")

out = {}
out["qdrant_before_grant"] = roles_payload(DOC)

r = requests.post(f"{BASE}/api/documents/{DOC}/permissions", headers=HA, json={"role": "EMPLOYEE"})
out["grant"] = {"status_code": r.status_code, "body": r.json()}
perm_id = r.json().get("id")

out["qdrant_after_grant"] = roles_payload(DOC)

r = requests.post(f"{BASE}/api/chat/query", headers=HB, timeout=300,
                  json={"query": "How many days of annual leave am I entitled to?",
                        "pipeline": "amm_rag"})
out["chat_after_grant_full"] = {"status_code": r.status_code, "response": r.json()}
print("chat status:", r.status_code)
resp = r.json()
print("answer len:", len(resp.get("answer") or ""),
      "citations:", len(resp.get("citations") or []),
      "confidence:", resp.get("confidence_score"),
      "quality:", resp.get("evidence_quality"))

if perm_id:
    r = requests.delete(f"{BASE}/api/documents/{DOC}/permissions/{perm_id}", headers=HA)
    out["revoke"] = {"status_code": r.status_code}
out["qdrant_after_revoke"] = roles_payload(DOC)

(ROOT / "05b_probe_full.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
print("wrote 05b_probe_full.json")
