"""05_access_control — clean re-run (the first attempt is quarantined: it used the
wrong grant field name, got HTTP 422, and then appended a second JSON document onto
the same file).

Proves, against the live API + live Qdrant:
  b) the other EMPLOYEE gets nothing from search AND chat on the owner's document,
     and GET /api/documents/{id} is 404 (existence never leaked)
  d) an ADMIN grant of the EMPLOYEE role (correct field: "role")
  e) after grant: GET 200, search returns the doc, Qdrant payload allowed_roles contains EMPLOYEE
  f) after revoke: again 404 / 0 results / allowed_roles restored
  h) MANAGER lists everything
  i) MANAGER gets 403 on delete, 403 on reindex, 403 on grant  (others' documents)
  l) non-admin gets 403 on /api/admin/users

Run: cd backend && .venv/Scripts/python.exe ../evidence/05_access_control/_05_access.py
No tokens or passwords are written to any output file.
"""
import json
import os
import pathlib
import subprocess
import time

import requests

BASE = "http://127.0.0.1:8000"
ROOT = pathlib.Path(__file__).resolve().parent
TARGET_DOC_ID = "4fbf44ea-fc5e-48ab-9a3b-a134748834ca"   # hr_leave_policy.txt, owner evidence-ingest
TARGET_DOC_NAME = "hr_leave_policy.txt"

OWNER = ("evidence-ingest@example.com", "EvidencePass1!")
USER_B = ("evidence-userb@example.com", "UserBPass1!")
ADMIN = ("evidence-admin@example.com", "AdminPass1!")
MANAGER = ("evidence-manager@example.com", "ManagerPass1!")


def log(m):
    print(m, flush=True)


def save(name, obj):
    (ROOT / name).write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
    log(f"  wrote {name}")


def pg(sql):
    env = dict(os.environ, PGPASSWORD="postgres")
    r = subprocess.run(
        f'psql -U postgres -h 127.0.0.1 -p 5433 -d amm_rag -tAc "{sql}"',
        shell=True, capture_output=True, text=True, env=env)
    return (r.stdout + r.stderr).strip()


def ensure_user(email, password, fullname, promote_to=None):
    r = requests.post(f"{BASE}/api/auth/register",
                      json={"email": email, "password": password, "full_name": fullname})
    if r.status_code == 409:
        pass  # already exists from a previous run
    elif r.status_code == 201:
        pass
    else:
        log(f"  register {email}: HTTP {r.status_code} {r.text[:120]}")
    if promote_to:
        pg(f"UPDATE users SET role_id = (SELECT id FROM roles WHERE name='{promote_to}') "
           f"WHERE email='{email}'")
    r = requests.post(f"{BASE}/api/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text[:200]}"
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, \
        body.get("user", {}).get("role", {}).get("name", "?")


def search(H, query, top_k=5):
    r = requests.post(f"{BASE}/api/search", headers=H, json={"query": query, "top_k": top_k})
    if r.status_code != 200:
        return r.status_code, []
    j = r.json()
    return r.status_code, (j if isinstance(j, list) else j.get("results", []))


def qdrant_allowed_roles(doc_id):
    from qdrant_client import QdrantClient
    qc = QdrantClient(url="http://localhost:6333")
    pts, _ = qc.scroll("enterprise_knowledge", limit=100, with_payload=True, with_vectors=False)
    mine = [p for p in pts if p.payload and p.payload.get("document_id") == str(doc_id)]
    vals = sorted({tuple(p.payload.get("allowed_roles") or []) for p in mine})
    return {"points_for_document": len(mine),
            "distinct_allowed_roles_values": [list(v) for v in vals],
            "sample_point": ({"id": mine[0].id, "payload": mine[0].payload} if mine else None)}


HO, role_o = ensure_user(*OWNER, "Evidence Ingest User")
HB, role_b = ensure_user(*USER_B, "User B")
HA, role_a = ensure_user(*ADMIN, "Admin", promote_to="ADMIN")
HM, role_m = ensure_user(*MANAGER, "Manager", promote_to="MANAGER")
log(f"roles: owner={role_o} userB={role_b} admin={role_a} manager={role_m}")

ev = {}

# b: user B — nothing before the grant
r = requests.get(f"{BASE}/api/documents/{TARGET_DOC_ID}", headers=HB)
ev["b_get_before_grant"] = {"status_code": r.status_code, "body": r.json()}
sc, res = search(HB, "annual leave entitlement")
ev["b_search_before_grant"] = {"status_code": sc, "result_count": len(res),
                               "file_names": [x.get("file_name") for x in res]}
r = requests.post(f"{BASE}/api/chat/query", headers=HB,
                  json={"query": "How many days of annual leave am I entitled to?",
                        "pipeline": "amm_rag"})
b = r.json() if r.status_code == 200 else {}
msg = b.get("message") or {}
expl = b.get("explanation") or {}
ev["b_chat_before_grant"] = {
    "status_code": r.status_code,
    "citations": msg.get("citations") or [],
    "confidence_score": (expl or msg).get("confidence_score"),
    "evidence_quality": expl.get("evidence_quality"),
    "answer": (msg.get("content") or "")[:300],
    "route": next((s.get("agent") for s in b.get("agent_trace", [])
                   if s.get("agent") in ("response_generation", "safe_fallback")), "?"),
}
log(f"b: chat_http={ev['b_chat_before_grant']['status_code']} search={sc}/{len(res)} "
    f"chat_route={ev['b_chat_before_grant']['route']}")

ev["qdrant_before_grant"] = qdrant_allowed_roles(TARGET_DOC_ID)

# d: admin grants EMPLOYEE
r = requests.post(f"{BASE}/api/documents/{TARGET_DOC_ID}/permissions",
                  headers=HA, json={"role": "EMPLOYEE"})
ev["d_admin_grant"] = {"cmd_field": "role", "status_code": r.status_code, "body": r.json()}
perm_id = r.json().get("id") if r.status_code in (200, 201) else None
log(f"d: grant HTTP {r.status_code} perm_id={perm_id}")

# e: after grant
r = requests.get(f"{BASE}/api/documents/{TARGET_DOC_ID}", headers=HB)
ev["e_get_after_grant"] = {"status_code": r.status_code,
                           "file_name": r.json().get("file_name") if r.status_code == 200 else None}
sc, res = search(HB, "annual leave entitlement")
ev["e_search_after_grant"] = {"status_code": sc, "result_count": len(res),
                              "file_names": [x.get("file_name") for x in res]}
r = requests.post(f"{BASE}/api/chat/query", headers=HB,
                  json={"query": "How many days of annual leave am I entitled to?",
                        "pipeline": "amm_rag"})
b = r.json() if r.status_code == 200 else {}
msg = b.get("message") or {}
expl = b.get("explanation") or {}
ev["e_chat_after_grant"] = {
    "status_code": r.status_code,
    "citations": msg.get("citations") or [],
    "confidence_score": (expl or msg).get("confidence_score"),
    "evidence_quality": expl.get("evidence_quality"),
    "answer": (msg.get("content") or "")[:300],
    "retrieval_attempts": expl.get("retrieval_attempts"),
    "route": next((s.get("agent") for s in b.get("agent_trace", [])
                   if s.get("agent") in ("response_generation", "safe_fallback")), "?"),
}
ev["qdrant_after_grant"] = qdrant_allowed_roles(TARGET_DOC_ID)
log(f"e: get={ev['e_get_after_grant']['status_code']} search={sc}/{len(res)}")

# f: revoke
if perm_id:
    r = requests.delete(f"{BASE}/api/documents/{TARGET_DOC_ID}/permissions/{perm_id}", headers=HA)
    ev["f_revoke"] = {"status_code": r.status_code}
r = requests.get(f"{BASE}/api/documents/{TARGET_DOC_ID}", headers=HB)
ev["f_get_after_revoke"] = {"status_code": r.status_code}
sc, res = search(HB, "annual leave entitlement")
ev["f_search_after_revoke"] = {"status_code": sc, "result_count": len(res),
                               "file_names": [x.get("file_name") for x in res]}
ev["qdrant_after_revoke"] = qdrant_allowed_roles(TARGET_DOC_ID)
log(f"f: revoke={ev.get('f_revoke', {}).get('status_code')} get={r.status_code} search={sc}/{len(res)}")

# h: manager sees all
r = requests.get(f"{BASE}/api/documents", headers=HM)
ev["h_manager_list"] = {"status_code": r.status_code, "doc_count": len(r.json()),
                        "names": [d["file_name"] for d in r.json()]}

# i: manager blocked from delete / reindex / grant on someone else's doc
r = requests.delete(f"{BASE}/api/documents/{TARGET_DOC_ID}", headers=HM)
ev["i_manager_delete"] = {"status_code": r.status_code, "body": r.json()}
r = requests.post(f"{BASE}/api/documents/{TARGET_DOC_ID}/reindex", headers=HM)
ev["i_manager_reindex"] = {"status_code": r.status_code, "body": r.json()}
r = requests.post(f"{BASE}/api/documents/{TARGET_DOC_ID}/permissions",
                  headers=HM, json={"role": "FINANCE"})
ev["i_manager_grant"] = {"status_code": r.status_code, "body": r.json()}
log(f"i: manager delete={ev['i_manager_delete']['status_code']} "
    f"reindex={ev['i_manager_reindex']['status_code']} grant={ev['i_manager_grant']['status_code']}")

# l/k: employee blocked from admin, admin allowed
r = requests.get(f"{BASE}/api/admin/users", headers=HB)
ev["l_employee_admin_users"] = {"status_code": r.status_code, "body": r.json()}
r = requests.get(f"{BASE}/api/admin/users", headers=HA)
ev["k_admin_users"] = {"status_code": r.status_code, "count": len(r.json())}
log(f"l/k: employee admin={ev['l_employee_admin_users']['status_code']} admin list={ev['k_admin_users']['count']}")

save("05_access_control.json", ev)
log("05 access-control re-run done.")
