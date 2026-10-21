"""
Agent pipeline evidence script.
Runs all 8 evaluation questions through BOTH baseline and amm_rag,
saving full JSON responses. Also exports the LangGraph diagram.
EMBEDDING_PROVIDER=sentence_transformers (real BGE), LLM_PROVIDER=template (offline stand-in)
"""
import json, time, requests, pathlib

BASE = "http://127.0.0.1:8000"
EVIDENCE = pathlib.Path(r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\06_agent_pipeline")

info = json.loads(pathlib.Path(
    r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\04_ingestion\04h_ingest_user.json").read_text())
TOKEN = info["token"]
H = {"Authorization": f"Bearer {TOKEN}"}

QUESTIONS = [
    ("q1_leave_days",   "How many days of annual leave are employees entitled to?"),
    ("q2_remote_days",  "How many days per week can employees work remotely?"),
    ("q3_mfa",          "What is required for remote access authentication?"),
    ("q4_revenue",      "What was the Q3 revenue?"),
    ("q5_password",     "How often must passwords be changed?"),
    ("q6_carryover",    "How many days of leave can be carried over to the next year?"),
    ("q7_contradiction","What is the current annual leave entitlement?"),
    ("q8_no_evidence",  "What is the office dress code policy?"),
]

def log(msg): print(msg, flush=True)

results = []
for qid, question in QUESTIONS:
    log(f"\n=== {qid}: {question[:60]}...")
    row = {"id": qid, "question": question}

    # baseline
    r = requests.post(f"{BASE}/api/chat/query", headers=H, json={
        "query": question, "pipeline": "baseline"
    })
    if r.status_code == 200:
        b = r.json()
        row["baseline"] = {
            "status_code": r.status_code,
            "answer_120": b.get("answer","")[:120],
            "citations": b.get("citations", []),
            "latency_ms": b.get("latency_ms"),
            "llm_name": b.get("llm_name"),
        }
        log(f"  baseline: HTTP {r.status_code} citations={len(b.get('citations',[]))} latency={b.get('latency_ms')}ms")
    else:
        row["baseline"] = {"status_code": r.status_code, "error": r.text[:200]}
        log(f"  baseline: HTTP {r.status_code} {r.text[:100]}")

    # amm_rag
    r = requests.post(f"{BASE}/api/chat/query", headers=H, json={
        "query": question, "pipeline": "amm_rag"
    })
    if r.status_code == 200:
        a = r.json()
        row["amm_rag"] = {
            "status_code": r.status_code,
            "answer_120": a.get("answer","")[:120],
            "confidence_score": a.get("confidence_score"),
            "evidence_quality": a.get("evidence_quality"),
            "citations": a.get("citations", []),
            "latency_ms": a.get("latency_ms"),
            "llm_name": a.get("llm_name"),
            "intent": a.get("explanation", {}).get("intent"),
            "contradictions": a.get("explanation", {}).get("contradictions", []),
            "agent_trace": a.get("agent_trace", []),
            "explanation": a.get("explanation", {}),
        }
        log(f"  amm_rag: HTTP {r.status_code} confidence={a.get('confidence_score'):.3f} quality={a.get('evidence_quality')} citations={len(a.get('citations',[]))} contradictions={len(a.get('explanation',{}).get('contradictions',[]))}")
    else:
        row["amm_rag"] = {"status_code": r.status_code, "error": r.text[:200]}
        log(f"  amm_rag: HTTP {r.status_code} {r.text[:100]}")

    results.append(row)
    time.sleep(0.5)

(EVIDENCE / "06a_pipeline_results.json").write_text(
    json.dumps(results, indent=2, default=str), encoding="utf-8")
log("\nAll pipeline results written.")

# Build summary table
log("\n=== Agent trace summary ===")
header = f"{'ID':<25} {'Intent':<20} {'Conf':>6} {'Qual':<8} {'Cit':>4} {'Contrad':>7} {'Route':<16} {'BaseL':>6} {'AmmL':>6}"
log(header)
log("-" * len(header))
for row in results:
    a = row.get("amm_rag", {})
    b = row.get("baseline", {})
    # find route from trace
    trace = a.get("agent_trace", [])
    route = "?"
    for step in trace:
        if step.get("agent") in ("response_generation", "safe_fallback"):
            route = step["agent"]
            break
    log(f"{row['id']:<25} {str(a.get('intent','?')):<20} {str(a.get('confidence_score','?')):>6} {str(a.get('evidence_quality','?')):<8} {len(a.get('citations',[])):>4} {len(a.get('contradictions',[])):>7} {route:<16} {str(b.get('latency_ms','?')):>6} {str(a.get('latency_ms','?')):>6}")

# LangGraph Mermaid export
try:
    import sys
    sys.path.insert(0, r"c:\Users\habee\Desktop\amm-rag-final-v4\backend")
    from app.agents.graph import get_compiled_graph
    graph = get_compiled_graph()
    mermaid = graph.get_graph().draw_mermaid()
    (EVIDENCE / "06b_langgraph_mermaid.md").write_text(
        f"```mermaid\n{mermaid}\n```\n", encoding="utf-8")
    log("LangGraph Mermaid diagram exported.")
except Exception as e:
    (EVIDENCE / "06b_langgraph_mermaid.md").write_text(f"Export failed: {e}", encoding="utf-8")
    log(f"LangGraph export failed: {e}")

log("Done.")
