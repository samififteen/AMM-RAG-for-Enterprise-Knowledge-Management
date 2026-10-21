import json, time, requests, pathlib, os, subprocess

BASE = "http://127.0.0.1:8000"
EVIDENCE = pathlib.Path(r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\05_access_control")

def log(msg): print(msg, flush=True)

def pg(sql):
    env = dict(os.environ, PGPASSWORD="postgres")
    r = subprocess.run(f'psql -U postgres -h 127.0.0.1 -p 5433 -d amm_rag -c "{sql}"',
        shell=True, capture_output=True, text=True, env=env)
    return r.stdout + r.stderr

def api(method, path, **kw):
    return getattr(requests, method)(f"{BASE}{path}", **kw)

def search(headers, query, top_k=5):
    r = api("post", "/api/search", headers=headers, json={"query": query, "top_k": top_k})
    results = r.json() if isinstance(r.json(), list) else r.json().get("results", [])
    return r.status_code, results

# Load ingest user
info = json.loads(pathlib.Path(
    r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\04_ingestion\04h_ingest_user.json").read_text())
TOKEN_A = info["token"]
HA = {"Authorization": f"Bearer {TOKEN_A}"}
DOC_IDS = info["doc_ids"]
TARGET_DOC_NAME = "hr_leave_policy.txt"
TARGET_DOC_ID = DOC_IDS[TARGET_DOC_NAME]

# User B
r = api("post", "/api/auth/register",
    json={"email": "evidence-userb@example.com", "password": "UserBPass1!", "full_name": "User B"})
if r.status_code not in (201, 400):
    log(f"Unexpected register: {r.status_code} {r.text}")
r = api("post", "/api/auth/login", data={"username": "evidence-userb@example.com", "password": "UserBPass1!"})
TOKEN_B = r.json()["access_token"]; HB = {"Authorization": f"Bearer {TOKEN_B}"}
USER_B_ROLE = r.json().get("user", {}).get("role", {}).get("name", "?")
log(f"User B: {USER_B_ROLE}")

# Admin
r = api("post", "/api/auth/register",
    json={"email": "evidence-admin@example.com", "password": "AdminPass1!", "full_name": "Admin"})
pg("UPDATE users SET role_id = (SELECT id FROM roles WHERE name='ADMIN') WHERE email='evidence-admin@example.com'")
r = api("post", "/api/auth/login", data={"username": "evidence-admin@example.com", "password": "AdminPass1!"})
TOKEN_ADMIN = r.json()["access_token"]; HADMIN = {"Authorization": f"Bearer {TOKEN_ADMIN}"}
log(f"Admin role: {r.json().get('user',{}).get('role',{}).get('name','?')}")

# Manager
r = api("post", "/api/auth/register",
    json={"email": "evidence-manager@example.com", "password": "ManagerPass1!", "full_name": "Manager"})
pg("UPDATE users SET role_id = (SELECT id FROM roles WHERE name='MANAGER') WHERE email='evidence-manager@example.com'")
r = api("post", "/api/auth/login", data={"username": "evidence-manager@example.com", "password": "ManagerPass1!"})
TOKEN_MANAGER = r.json()["access_token"]; HMANAGER = {"Authorization": f"Bearer {TOKEN_MANAGER}"}
log(f"Manager role: {r.json().get('user',{}).get('role',{}).get('name','?')}")

ev = {}

# 5b: User B cannot see doc
r = api("get", f"/api/documents/{TARGET_DOC_ID}", headers=HB)
ev["5b_get_before_grant"] = {"status_code": r.status_code, "body": r.json()}
log(f"5b GET before grant: HTTP {r.status_code}")

sc, results = search(HB, "annual leave")
ev["5b_search_before_grant"] = {"status_code": sc, "result_count": len(results), "file_names": [x.get("file_name") for x in results]}
log(f"5b search before grant: HTTP {sc} results={len(results)}")

# 5d: Admin grants EMPLOYEE
r = api("post", f"/api/documents/{TARGET_DOC_ID}/permissions", headers=HADMIN, json={"role_name": "EMPLOYEE"})
ev["5d_admin_grant"] = {"status_code": r.status_code, "body": r.json()}
PERMISSION_ID = r.json().get("id")
log(f"5d grant: HTTP {r.status_code} perm_id={PERMISSION_ID}")

# 5e: User B search after grant
sc, results = search(HB, "annual leave")
ev["5e_search_after_grant"] = {"status_code": sc, "result_count": len(results), "file_names": [x.get("file_name") for x in results]}
log(f"5e search after grant: HTTP {sc} results={len(results)}")

r = api("get", f"/api/documents/{TARGET_DOC_ID}", headers=HB)
ev["5e_get_after_grant"] = {"status_code": r.status_code}
log(f"5e GET after grant: HTTP {r.status_code}")

# 5f: Revoke and re-search
if PERMISSION_ID:
    r = api("delete", f"/api/documents/{TARGET_DOC_ID}/permissions/{PERMISSION_ID}", headers=HADMIN)
    ev["5f_revoke"] = {"status_code": r.status_code}
    log(f"5f revoke: HTTP {r.status_code}")

sc, results = search(HB, "annual leave")
ev["5f_search_after_revoke"] = {"status_code": sc, "result_count": len(results), "file_names": [x.get("file_name") for x in results]}
log(f"5f search after revoke: HTTP {sc} results={len(results)}")

# 5h: Manager sees all
r = api("get", "/api/documents", headers=HMANAGER)
ev["5h_manager_list"] = {"status_code": r.status_code, "doc_count": len(r.json()), "names": [d["file_name"] for d in r.json()]}
log(f"5h manager list: HTTP {r.status_code} count={len(r.json())}")

# 5i: Manager delete forbidden
r = api("delete", f"/api/documents/{TARGET_DOC_ID}", headers=HMANAGER)
ev["5i_manager_delete"] = {"status_code": r.status_code, "body": r.json()}
log(f"5i manager delete: HTTP {r.status_code}")

# 5j: Manager grant forbidden  
r = api("post", f"/api/documents/{TARGET_DOC_ID}/permissions", headers=HMANAGER, json={"role_name": "FINANCE"})
ev["5j_manager_grant"] = {"status_code": r.status_code, "body": r.json()}
log(f"5j manager grant: HTTP {r.status_code}")

# 5l: Employee accesses /admin/users (forbidden)
r = api("get", "/api/admin/users", headers=HA)
ev["5l_employee_admin"] = {"status_code": r.status_code, "body": r.json()}
log(f"5l employee /admin/users: HTTP {r.status_code}")

# 5k: Admin list users
r = api("get", "/api/admin/users", headers=HADMIN)
ev["5k_admin_list_users"] = {"status_code": r.status_code, "count": len(r.json())}
log(f"5k admin /admin/users: HTTP {r.status_code} count={len(r.json())}")

# Save
(EVIDENCE / "05_access_control.json").write_text(json.dumps(ev, indent=2, default=str), encoding="utf-8")
(EVIDENCE / "05_user_tokens.json").write_text(json.dumps({
    "user_a": {"email": info["email"], "token": TOKEN_A, "role": "EMPLOYEE"},
    "user_b": {"email": "evidence-userb@example.com", "token": TOKEN_B, "role": "EMPLOYEE"},
    "admin":  {"email": "evidence-admin@example.com",  "token": TOKEN_ADMIN, "role": "ADMIN"},
    "manager":{"email": "evidence-manager@example.com","token": TOKEN_MANAGER, "role": "MANAGER"},
    "doc_ids": DOC_IDS,
}, indent=2), encoding="utf-8")

log("Done.")
