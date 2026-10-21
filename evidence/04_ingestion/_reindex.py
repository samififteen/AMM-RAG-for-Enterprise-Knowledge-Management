import json, time, requests, pathlib

BASE = "http://127.0.0.1:8000"
EVIDENCE = pathlib.Path(r"c:\Users\habee\Desktop\amm-rag-final-v4\evidence\04_ingestion")

user_info = json.loads((EVIDENCE / "04h_ingest_user.json").read_text())
H = {"Authorization": f"Bearer {user_info['token']}"}

doc_ids = user_info["doc_ids"]
need_reindex = [name for name, did in doc_ids.items() if did]

print("Reindexing all docs to ensure BGE embeddings...", flush=True)
for name in need_reindex:
    did = doc_ids[name]
    r = requests.post(f"{BASE}/api/documents/{did}/reindex", headers=H)
    print(f"  {name}: reindex HTTP {r.status_code}", flush=True)
    time.sleep(0.5)

# Poll all
print("Polling for completion...", flush=True)
for name, did in doc_ids.items():
    if not did: continue
    for _ in range(60):
        r = requests.get(f"{BASE}/api/documents/{did}", headers=H)
        d = r.json()
        if d["status"] in ("COMPLETED", "FAILED"):
            print(f"  {name}: {d['status']}", flush=True)
            break
        time.sleep(2)

# Get chunk summaries again
chunk_summary = {}
for name, did in doc_ids.items():
    if not did: continue
    chunks = requests.get(f"{BASE}/api/documents/{did}/chunks", headers=H).json()
    chunk_summary[name] = {
        "doc_id": did,
        "chunk_count": len(chunks),
        "modalities": sorted({c["modality"] for c in chunks}),
        "embedding_model": chunks[0].get("embedding_model") if chunks else None,
        "has_qdrant_id": bool(chunks[0].get("qdrant_point_id")) if chunks else False,
    }
    print(f"  {name}: chunks={len(chunks)} embed={chunk_summary[name]['embedding_model']} qdrant={chunk_summary[name]['has_qdrant_id']}", flush=True)

(EVIDENCE / "04i_chunk_summary_after_reindex.json").write_text(
    json.dumps(chunk_summary, indent=2, default=str), encoding="utf-8")
print("Done.", flush=True)
