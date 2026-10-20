# 00 — Proof Plan

Each row is one evidence item from Phase 2. "Cannot run" items state the blocking reason.
Run date assessed: 2026-10-20.

Active providers for all runs unless otherwise noted:
- EMBEDDING_PROVIDER=sentence_transformers (BAAI/bge-small-en-v1.5, dim=384, REAL)
- LLM_PROVIDER=ollama (NOT running) — live chat queries degrade to "unavailable" message; test suite forces LLM_PROVIDER=template

---

## Item 1 — Environment (01_environment/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 1a. Python version | `.venv\Scripts\python.exe --version` | Python 3.12.x as required |
| 1b. pip freeze vs requirements.txt | `.venv\Scripts\pip.exe freeze` | All pinned packages installed |
| 1c. psql version | `psql --version` | PostgreSQL 16 available |
| 1d. Qdrant version | `Invoke-WebRequest http://localhost:6333/` | Qdrant 1.11.3 running |
| 1e. Tesseract version | `tesseract --version` | Tesseract 5.x available for OCR |
| 1f. Ollama (if present) | `ollama --version` | CLI present; server NOT running |
| 1g. Active providers | Read from backend/.env (JWT_SECRET redacted) | Which providers are real vs offline |
| 1h. Qdrant health | `GET http://localhost:6333/healthz` | Qdrant responds to health check |
| 1i. App health | `GET http://localhost:8000/api/health` | FastAPI server running |

---

## Item 2 — Tests (02_tests/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 2a. Full pytest -v | `pytest -v` (in backend/) | 153 tests pass against real Postgres + Qdrant with offline providers |
| 2b. Summary | `pytest -q --tb=short` | Single-line summary with exact count |
| 2c. Per-file counts | `pytest --collect-only -q` | 153 tests distributed across 18 test files |
| 2d-auth | `pytest tests/test_auth.py -v` | JWT registration/login flows work |
| 2d-rbac | `pytest tests/test_rbac.py tests/test_admin.py tests/test_permissions.py -v` | RBAC enforcement and permission grants |
| 2d-agents | `pytest tests/test_agents.py -v` | LangGraph nodes, confidence formula, retry routing |
| 2d-contradiction | `pytest tests/test_contradiction_detection.py tests/test_contradiction_response.py -v` | Numeric contradiction detection and disclosure |
| 2d-vector | `pytest tests/test_vector_store.py -v` | Qdrant CRUD and authorization filter |
| 2d-extraction | `pytest tests/test_extraction.py -v` | Multi-format extraction + OCR fallback |
| 2d-chat | `pytest tests/test_chat.py -v` | Conversation persistence and deletion |

---

## Item 3 — Database (03_database/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 3a. Migrations in order | `alembic upgrade head` on fresh amm_rag DB | All 6 migrations apply cleanly |
| 3b. Current / history | `alembic current` + `alembic history` | Migration chain is intact |
| 3c. Table list | `psql -c "\dt"` against amm_rag | Schema matches what code creates |
| 3d. Column detail | `psql -c "\d+ documents"` etc. for 6 tables | Column types and constraints match ORM |
| 3e. Seeded roles | `SELECT name FROM roles` | 6 roles seeded by migration |
| 3f. Real rows after pipeline runs (items 4-6) | SELECT with text truncated to 80 chars | documents, document_chunks, query_logs, verification_results, agent_executions populated |
| 3g. Unused tables empty | `SELECT COUNT(*) FROM feedback` etc. | feedback, retrieval_logs, permissions, role_permissions are empty — documenting the gaps |

---

## Item 4 — Ingestion (04_ingestion/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 4a. Start API | `uvicorn app.main:app --port 8000` | Server starts without errors |
| 4b. Register test user | `POST /api/auth/register` | Auth flow works |
| 4c. Upload 5 sample docs | `POST /api/documents/upload` for each .txt in data/sample_documents/ | Upload, UPLOADED→PROCESSING→COMPLETED transitions |
| 4d. Poll status until COMPLETED | `GET /api/documents/{id}` in loop | Background extraction pipeline runs |
| 4e. Chunk counts | `GET /api/documents/{id}/chunks` | Chunks created per document |
| 4f. Validation: bad extension (.exe) | Upload test.exe | HTTP 400 with extension error |
| 4g. Validation: empty file | Upload 0-byte file | HTTP 400 with empty file error |
| 4h. Validation: PDF with text content | Upload .pdf file that is actually plain text | FAILED status with content mismatch note (not 400) |
| 4i. Validation: oversized file (>50 MB) | `fsutil file createnew bigfile.bin 52428800` then upload | HTTP 413 |
| 4j. Multi-format synthetic docs | Python-created PDF/DOCX/PPTX/XLSX/PNG | Chunks with correct modality values |
| 4k. OCR proof | Scanned-style image upload | OCR extracts text via Tesseract (Tesseract v5.4 available) |
| 4l. Qdrant collection info | `GET http://localhost:6333/collections/enterprise_knowledge` | Vector size=384, distance=Cosine, point count |
| 4m. Qdrant payload sample | `POST /api/search` for a query | Points with document_id, owner_id, allowed_roles, modality in payload |

---

## Item 5 — Access Control (05_access_control/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 5a. Create 4 users | Register user A (EMPLOYEE), user B (EMPLOYEE), promote admin, promote manager via SQL | User creation and role promotion |
| 5b. User B searches for user A's private doc | `POST /api/search` as user B | Returns empty — cross-user isolation enforced at Qdrant |
| 5c. User B GET /api/documents/{id} for user A's doc | `GET /api/documents/{id}` as user B | HTTP 404 (not 403 — document existence not revealed) |
| 5d. ADMIN grants EMPLOYEE access | `POST /api/documents/{id}/permissions` as ADMIN | Grant recorded in DB + Qdrant payload updated |
| 5e. User B searches after grant | `POST /api/search` as user B again | Now returns the document — grant took effect |
| 5f. ADMIN revokes; user B searches again | DELETE permission then search | Empty again — revocation took effect |
| 5g. Qdrant payload before/after | `POST /collections/enterprise_knowledge/points/scroll` | allowed_roles changes from [] to ["EMPLOYEE"] and back |
| 5h. MANAGER reads all | `GET /api/documents` as MANAGER | Sees all documents |
| 5i. MANAGER gets 403 on delete | `DELETE /api/documents/{id}` as MANAGER for doc they don't own | HTTP 403 |
| 5j. MANAGER gets 403 on grant | `POST /api/documents/{id}/permissions` as MANAGER | HTTP 403 (ADMIN-only) |
| 5k. ADMIN deletes successfully | `DELETE /api/documents/{id}` as ADMIN | HTTP 204 |
| 5l. Non-admin calls /admin/users | `GET /api/admin/users` as EMPLOYEE | HTTP 403 |
| 5m. Register with role in body | `POST /api/auth/register` with role field | Role field ignored; user gets EMPLOYEE (if schema allows sending it; otherwise note "cannot be attempted") |

---

## Item 6 — Agent Pipeline (06_agent_pipeline/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 6a. High-confidence question | `POST /api/chat/query` with pipeline=amm_rag AND pipeline=baseline for same question | Route taken depends on confidence; with BGE embeddings, high confidence may be reached |
| 6b. Medium-confidence / retry | Question that produces medium confidence first | retrieval_attempts=2, doubled top_k visible in agent_trace |
| 6c. Safe fallback | Question with no matching document | LLM not called; safe_fallback in agent_trace; no citations |
| 6d. Contradiction question | "What is the current annual leave entitlement?" | Surfaces 20 days vs 15 days conflict across hr_leave_policy.txt and hr_leave_policy_2024_addendum.txt |
| 6e. No-evidence question | "What is the office dress code policy?" | Declines to answer; empty citations |
| 6f. AMM-RAG vs baseline comparison | Same 5 questions through both pipelines | Latency, citations, confidence visible in saved JSON |
| 6g. Agent trace summary table | Built from saved JSON by script | Intent, modalities, attempts, confidence, tier, route, citations, contradictions per question |
| 6h. LangGraph Mermaid export | `get_compiled_graph().get_graph().draw_mermaid()` | Real graph structure exported |
| 6i. Conversation persistence | `GET /api/chat/conversations` and one detail | Conversations and messages persist in DB |
| 6j. Real embeddings sub-run | Separate run with EMBEDDING_PROVIDER=sentence_transformers (already active) | Kept in 06_agent_pipeline/ as primary results |
| 6k. Ollama LLM run | CANNOT RUN — Ollama server not running on this machine | Not tested; noted in MANIFEST |

---

## Item 7 — Evaluation (07_evaluation/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 7a. Run evaluation | `python -m app.evaluation.run_evaluation` (in backend/) | Evaluation harness runs end-to-end; report.json + report.md written |
| 7b. Copy report files | Copy data/evaluation/report.json + report.md into evidence/07_evaluation/ | Preserve generated output |
| 7c. Metric table | Built from report.json | baseline vs amm_rag for each metric with REAL/PROXY labels |
| 7d. Per-question detail | From report.json cases array | Which questions failed and why |
| 7e. Real vs offline warning | From report.md header note | Provider used (sentence_transformers/template) clearly labeled |
| 7f. Second run for reproducibility | Run evaluation again; compare REAL metrics | Whether deterministic metrics reproduce exactly |
| 7g. Real model run | CANNOT RUN (fully) — LLM_PROVIDER=ollama not running; runs with template LLM. Embedding is real (sentence_transformers). | Noted in MANIFEST |

**Warning (per prompt instructions)**: Running the evaluation script resets the eval user's documents and the enterprise_knowledge Qdrant collection for the evaluation user. This affects only the evaluation user's data, not other users.

---

## Item 8 — Charts (08_charts/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 8a. make_charts.py | Python script reading report.json + 06_agent_pipeline JSON | Produces 5 chart types |
| 8b-REAL metrics chart | matplotlib bar chart, baseline vs amm_rag for REAL metrics | retrieval_precision, retrieval_recall_at_k, citation_correctness |
| 8c-PROXY metrics chart | Same for PROXY metrics | answer_relevance_proxy, hallucination_rate_proxy |
| 8d-Confidence per question | Line chart with 0.65 and 0.85 threshold lines | Confidence scores across 8 questions |
| 8e-Signal breakdown | Stacked/grouped bar chart, 4 signals + penalty per question | Confidence formula components |
| 8f-Latency chart | Bar chart, baseline vs amm_rag latency per question | Latency comparison |

---

## Item 9 — Frontend (09_frontend/)

| Sub-item | Command | Code behaviour it proves |
|----------|---------|--------------------------|
| 9a. npm install + build | `npm install && npm run build` in frontend/ | Frontend builds without errors |
| 9b. Screenshots | Playwright Chromium screenshots of login, documents, chat, admin pages | UI works end-to-end |

Note: This item is conditional on npm install succeeding. Will attempt and report result in MANIFEST.

---

## Items Cannot Run

| Item | Reason |
|------|--------|
| 6k — Ollama LLM queries | Ollama server is not running. CLI version 0.34.4 is installed but `ollama serve` has not been started. No llama3.1 model has been pulled on this machine. |
| 7g — Full real-model evaluation | LLM_PROVIDER=ollama requires Ollama server. Embedding provider is real (sentence_transformers). Evaluation will run with template LLM only. |
| 4i — 52 MB file test | Can create via fsutil on Windows; will attempt. If filesystem prevents it, will note. |
| Docker compose validation | Not required by this evidence plan. Explicitly excluded per README limitations. |
