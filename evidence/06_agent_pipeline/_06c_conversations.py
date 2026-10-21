"""06c — conversation persistence proof (standalone; the main 06 script crashed in
this section because the conversation detail endpoint returns {id,title,messages},
not a bare list — fixed in _06_pipeline.py too).

Reads the conversation id captured in 06a_pipeline_results.json, then:
  GET  /api/chat/conversations            -> the conversation is listed
  GET  /api/chat/conversations/{id}       -> ordered user/assistant messages
  POST /api/chat/query (same conversation) -> follow-up answer in the same thread
  GET  /api/chat/conversations/{id}       -> message count grew, order preserved
"""
import json
import pathlib

import requests

BASE = "http://127.0.0.1:8000"
ROOT = pathlib.Path(__file__).resolve().parent
EMAIL = "evidence-ingest@example.com"
PASS = "EvidencePass1!"

results = json.loads((ROOT / "06a_pipeline_results.json").read_text(encoding="utf-8"))
conversation_id = None
for row in results:
    a = row["amm_rag"]["full_response"] or {}
    if a.get("conversation_id"):
        conversation_id = a["conversation_id"]
assert conversation_id, "no conversation_id found in 06a"

r = requests.post(f"{BASE}/api/auth/login", data={"username": EMAIL, "password": PASS})
assert r.status_code == 200, r.text
H = {"Authorization": f"Bearer {r.json()['access_token']}"}

conv = {"conversation_id": conversation_id}

r = requests.get(f"{BASE}/api/chat/conversations", headers=H)
conv["list_status"] = r.status_code
conv["listed"] = r.json()

r = requests.get(f"{BASE}/api/chat/conversations/{conversation_id}", headers=H)
detail = r.json() if r.status_code == 200 else {}
conv["get_status"] = r.status_code
conv["conversation_title"] = detail.get("title")
msgs = detail.get("messages", [])
conv["message_count_before_followup"] = len(msgs)
conv["messages_before_followup"] = [
    {"role": m.get("role"), "pipeline": m.get("pipeline"),
     "confidence_score": m.get("confidence_score"),
     "n_citations": len(m.get("citations") or []),
     "content_80": (m.get("content") or "")[:80]} for m in msgs]

r = requests.post(f"{BASE}/api/chat/query", headers=H, timeout=300,
                  json={"query": "And what does the addendum change?",
                        "pipeline": "amm_rag", "conversation_id": conversation_id})
fu = r.json() if r.status_code == 200 else {}
conv["followup"] = {
    "http": r.status_code,
    "answer_200": ((fu.get("message") or {}).get("content") or "")[:200],
    "n_citations": len((fu.get("message") or {}).get("citations") or []),
    "confidence_score": (fu.get("explanation") or {}).get("confidence_score"),
    "route": next((s.get("agent") for s in fu.get("agent_trace", [])
                   if s.get("agent") in ("response_generation", "safe_fallback")), "?"),
}

r = requests.get(f"{BASE}/api/chat/conversations/{conversation_id}", headers=H)
detail2 = r.json() if r.status_code == 200 else {}
conv["message_count_after_followup"] = len(detail2.get("messages", []))
conv["sequence_index_order"] = [m.get("sequence_index") for m in detail2.get("messages", [])]

# one more user must not see this conversation
r2 = requests.post(f"{BASE}/api/auth/login",
                   data={"username": "evidence-userb@example.com", "password": "UserBPass1!"})
HB = {"Authorization": f"Bearer {r2.json()['access_token']}"}
r = requests.get(f"{BASE}/api/chat/conversations/{conversation_id}", headers=HB)
conv["other_user_get_status"] = r.status_code  # expected 404

(ROOT / "06c_conversations.json").write_text(json.dumps(conv, indent=2, default=str), encoding="utf-8")
print("wrote 06c_conversations.json")
print("count:", conv["message_count_before_followup"], "->", conv["message_count_after_followup"],
      "| followup:", conv["followup"]["route"], "| other user sees:", conv["other_user_get_status"])
