# 00 — Backend Understanding

All statements here are derived from reading the source files listed in parentheses.
No claims are inferred or guessed; where something is ambiguous, "unknown" is used.

---

## 1. Request Lifecycle

### Upload to searchable chunks

| Step | File | Function / key line |
|------|------|---------------------|
| 1. HTTP POST /api/documents/upload arrives | app/api/documents.py | upload_document() |
| 2. Extension allow-list check | app/ingestion/validation.py | validate_extension() |
| 3. File streamed to ./storage/documents/<uuid>.<ext> | app/services/storage.py | save_upload() |
| 4. Empty-file check (0 bytes → 400) | app/api/documents.py | lines 60-62 |
| 5. Magic-byte sniff for content/extension mismatch | app/ingestion/validation.py | validate_content_matches_extension() |
| 6. Mismatch: document row created with status=FAILED; no background task queued | app/api/documents.py | lines 70-86 |
| 7. Match: document row created with status=UPLOADED; extraction queued | app/api/documents.py | line 94 |
| 8. Background: status → PROCESSING | app/services/extraction_service.py | process_document_background() line 67 |
| 9. Existing chunks + Qdrant points cleared (for reindex idempotency) | app/services/extraction_service.py | lines 75-88 |
| 10. Format-specific extractor called | app/ingestion/pipeline.py | extract_document() → _EXTRACTORS[file_type] |
| 11. Extracted units chunked to ≤ CHUNK_MAX_CHARS with CHUNK_OVERLAP_CHARS overlap | app/ingestion/chunking.py | split_into_chunks() |
| 12. All chunk texts embedded in one batched call | app/services/extraction_service.py | lines 115-125 |
| 13. DocumentChunk rows flushed to Postgres | app/services/extraction_service.py | line 148 |
| 14. Chunks with embeddings upserted to Qdrant; qdrant_point_id written | app/services/extraction_service.py | lines 151-164 |
| 15. Document.status → COMPLETED (or FAILED with error_message) | app/services/extraction_service.py | lines 167-172 |

### Question to answer (AMM-RAG pipeline)

| Step | File | Function |
|------|------|----------|
| 1. POST /api/chat/query with pipeline=amm_rag | app/api/chat.py | query() |
| 2. Conversation created/fetched; user message stored | app/services/chat_service.py | get_or_create_conversation(), add_message() |
| 3. QueryLog row inserted with status=pending | app/api/chat.py | lines 79-86 |
| 4. LangGraph compiled graph invoked | app/services/rag/amm_rag.py | answer_query() → graph.invoke() |
| 5-11. Agents run (see section 2 below) | app/agents/ | (see section 2) |
| 12. VerificationResult + AgentExecution rows written | app/api/chat.py | lines 49-63 |
| 13. Assistant message stored with citations + confidence | app/services/chat_service.py | add_message() |
| 14. ChatQueryResponse returned with explanation and agent_trace | app/api/chat.py | lines 110-117 |

---

## 2. The LangGraph Workflow

### Nodes (in execution order)

| # | Node name | File | What it does |
|---|-----------|------|--------------|
| 1 | query_understanding | app/agents/query_understanding.py | Rule-based intent classification + modality keyword detection + entity extraction. No LLM call. |
| 2 | modality_selection | app/agents/modality_selection.py | Maps query-level modality categories to stored chunk modality values; builds retrieval_plan with modality_filter and strategy. |
| 3 | authorization_context | app/agents/authorization.py | Records auth context in trace; actual filter enforcement happens inside the next step. |
| 4 | adaptive_retrieval | app/agents/retrieval.py | Embeds query; searches Qdrant with RBAC filter + optional modality filter. On retry (attempt > 1), doubles top_k. |
| 5 | evidence_verification | app/agents/verification.py | Computes confidence from 4 signals; calls detect_contradictions(); emits evidence_quality label. |
| 6a | response_generation | app/agents/response_generation.py | Reached for high/medium-retried confidence. Calls LLM; builds citations. |
| 6b | safe_fallback | app/agents/response_generation.py | Reached for low confidence OR retrieval error. LLM is NEVER called here. Returns a canned message. |
| 7 | explainability | app/agents/explainability.py | Assembles the explanation dict (confidence, strategy, sources, contradictions, intent). Last node before END. |

### Edge wiring (app/agents/graph.py)

START → query_understanding → modality_selection → authorization_context → adaptive_retrieval → evidence_verification

After evidence_verification, the router _route_after_verification decides:

| Condition | Route |
|-----------|-------|
| retrieval_error is set | → safe_fallback |
| evidence_quality == "high" | → response_generation |
| evidence_quality == "medium" AND retrieval_attempts < 2 | → adaptive_retrieval (retry) |
| evidence_quality == "low" | → safe_fallback |
| evidence_quality == "medium" AND retrieval_attempts >= 2 (already retried) | → response_generation |

Both response_generation and safe_fallback route unconditionally to explainability → END.

---

## 3. Confidence Formula

Source: app/agents/verification.py:57-103 and app/core/config.py:90-96.

```
confidence = W_RETRIEVAL   * retrieval_score
           + W_AGREEMENT   * evidence_agreement
           + W_SOURCE_QUAL * source_quality
           + W_COVERAGE    * answer_coverage
           - contradiction_penalty
```

Result is clamped to [0.0, 1.0].

### Signal definitions (all computed from retrieved results, no LLM self-rating)

| Signal | Formula | What it measures |
|--------|---------|-----------------|
| retrieval_score | mean(scores) clamped to [0,1] | Average cosine similarity of retrieved chunks |
| evidence_agreement | 1 - CV where CV = pstdev/mean (single result: the score itself) | How tightly clustered the top scores are |
| source_quality | distinct_documents / len(results) | Fraction of results from different documents |
| answer_coverage | len(results) / min(top_k, 3) — cap at 3, not raw top_k | Whether enough results came back relative to a small fixed target |
| contradiction_penalty | min(0.15 * n_contradictions, 0.5) | Per-contradiction deduction, capped at 0.5 |

### Weights and thresholds (from app/core/config.py)

| Config key | Default value | Role |
|------------|--------------|------|
| CONFIDENCE_WEIGHT_RETRIEVAL | 0.35 | W_RETRIEVAL |
| CONFIDENCE_WEIGHT_AGREEMENT | 0.25 | W_AGREEMENT |
| CONFIDENCE_WEIGHT_SOURCE_QUALITY | 0.20 | W_SOURCE_QUAL |
| CONFIDENCE_WEIGHT_COVERAGE | 0.20 | W_COVERAGE |
| CONFIDENCE_HIGH_THRESHOLD | 0.85 | Above → "high" quality |
| CONFIDENCE_MEDIUM_THRESHOLD | 0.65 | Between 0.65-0.85 → "medium" quality |
| (below medium) | — | → "low" quality |

---

## 4. Authorization Model

Source: app/services/document_service.py:24 and app/retrieval/vector_store.py:36.

_ELEVATED_ROLES = {"ADMIN", "MANAGER"}

| User role | PostgreSQL (list/get document) | Qdrant (search) |
|-----------|-------------------------------|-----------------|
| ADMIN or MANAGER | All documents, no filter | query_filter=None — Qdrant returns all points |
| EMPLOYEE / HR / FINANCE / VIEWER | Own documents OR documents with a DocumentPermission grant for their role | should filter: owner_id == user.id OR allowed_roles contains user.role.name |

The should means Qdrant OR logic. ADMIN/MANAGER bypass it entirely with no filter.

### Granting and syncing

1. POST /api/documents/{id}/permissions (ADMIN only) → inserts DocumentPermission row → calls sync_chunk_allowed_roles().
2. sync_chunk_allowed_roles() (document_service.py:149-174) recomputes allowed_roles list from all current grants, writes to every DocumentChunk.allowed_roles in Postgres, then calls update_allowed_roles() to push the same list to Qdrant payload without re-embedding.
3. Revoke goes through the same sync path so removal takes effect immediately.

### Who is ADMIN / MANAGER

No self-service promotion exists. Registrations always receive EMPLOYEE role (migration 68cfbf2b06ef; auth_service.register_user()). Promotion requires direct SQL UPDATE. The PATCH /api/admin/users/{id}/role endpoint requires ADMIN access to use — bootstrap requires direct DB write.

---

## 5. Upload Validation Rules

Source: app/ingestion/validation.py and app/api/documents.py.

### Extension allow-list (app/core/config.py:84-87)

Allowed: .pdf  .docx  .pptx  .xlsx  .txt  .md  .png  .jpg  .jpeg

Any other extension → UnsupportedFileTypeError → HTTP 400 immediately (before file is stored).

### Magic-byte check (app/ingestion/validation.py:46-55)

| Extension | Signature checked |
|-----------|------------------|
| .pdf | Must start with %PDF- |
| .docx, .pptx, .xlsx | Must start with ZIP magic bytes (PK\x03\x04, PK\x05\x06, or PK\x07\x08) |
| .png | \x89PNG\r\n\x1a\n |
| .jpg, .jpeg | \xff\xd8\xff |
| .txt, .md | No check (free-form text has no reliable magic bytes) |

A mismatch does NOT return a 400. The document row is created with status=FAILED and an error_message explaining the mismatch (spec section 4: "track ingestion status and errors").

### Size limit

MAX_UPLOAD_SIZE_MB = 50 (app/core/config.py:83). Enforced by save_upload() in app/services/storage.py via 1 MB streaming chunks. Exceeding → FileTooLargeError → HTTP 413.

### Empty file handling

After save_upload() succeeds, if size_bytes == 0, the stored file is deleted and HTTP 400 is returned immediately (app/api/documents.py:60-62). Check happens after storage because UploadFile provides no pre-stream size.

---

## 6. Provider Matrix

| Provider key | Type | Real or offline stand-in? | Notes |
|---|---|---|---|
| sentence_transformers | Embedding | REAL | Uses BAAI/bge-small-en-v1.5 (384-dim). Confirmed available on this machine (model loaded, dim=384). |
| local_hash | Embedding | OFFLINE STAND-IN | Deterministic hashing trick (bag-of-words, L2-normalized). Captures vocabulary overlap, NOT semantic meaning. Used by test suite. |
| ollama | LLM | REAL (when server runs) | Talks to http://localhost:11434. Model llama3.1 by default. NOT available on this machine (server not running). |
| openai_compatible | LLM | REAL (when configured) | Generic OpenAI-compatible REST API. Requires LLM_BASE_URL and LLM_API_KEY. Not tested on this machine. |
| gemini | LLM | REAL (when configured) | Google Gemini API. Requires LLM_API_KEY. Not tested on this machine. |
| template | LLM | OFFLINE STAND-IN | Not an AI. Deterministically echoes context block from the RAG prompt. Used by test suite. |

Active configuration on this machine (from backend/.env, JWT_SECRET redacted):
- EMBEDDING_PROVIDER=sentence_transformers (BGE model cached/available)
- LLM_PROVIDER=ollama, LLM_MODEL=llama3.1 (server NOT running)

---

## 7. Database Tables

### Tables written to by application code

| Table | Written by | Notes |
|-------|-----------|-------|
| roles | Migration 68cfbf2b06ef (seed) + admin_service.change_user_role() | 6 roles seeded at migration time |
| users | auth_service.register_user() | Role always EMPLOYEE at registration |
| documents | document_service.create_document(), extraction_service.process_document_background() | Status transitions: UPLOADED→PROCESSING→COMPLETED/FAILED |
| document_chunks | extraction_service.process_document_background() | Cleared and re-created on reindex |
| document_permissions | document_service.grant_document_permission(), revoke_document_permission() | ADMIN-only |
| conversations | chat_service.get_or_create_conversation() | Auto-created on first query |
| messages | chat_service.add_message() | User + assistant messages |
| query_logs | app/api/chat.py:query() | One row per chat query |
| verification_results | app/api/chat.py:_run_amm_rag() | Only for amm_rag pipeline |
| agent_executions | app/api/chat.py:_run_amm_rag() | One row per graph node, only for amm_rag |

### Tables created by migrations but never written to by any service

| Table | Source of no-write determination |
|-------|----------------------------------|
| feedback | app/models/feedback.py exists; no service/endpoint/test writes to it. PROJECT_DOCUMENTATION.md §13.2 confirms "feedback table exists, unused". |
| retrieval_logs | ORM model in app/models/logs.py:45; relationship on QueryLog defined but never populated. |
| permissions | Schema + ORM in app/models/user.py:39. No Permission rows ever created. RBAC is role-scoped at document level, not fine-grained. |
| role_permissions | Join table for permissions — same situation: no data ever inserted. |

---

## 8. Test Suite Map

Source: `pytest --collect-only -q` run on this machine (153 tests collected, 2026-10-20).

| Test file | Tests | What it covers |
|-----------|-------|----------------|
| test_admin.py | 7 | Role changes, /admin/users 403 for non-admin |
| test_admin_stats.py | 4 | /admin/stats aggregation |
| test_agents.py | 16 | Query classifier, modality mapping, confidence formula, full graph runs, infra-vs-no-evidence distinction, retry logic |
| test_auth.py | 11 | Register, login, JWT, duplicate email, logout |
| test_chat.py | 14 | Conversation persistence, continuation, cross-user 404, conversation deletion + isolation |
| test_chunking.py | 5 | Size-bounded text splitting, overlap |
| test_contradiction_detection.py | 9 | Numeric claim matching, false-positive guards, deduplication, recency note |
| test_contradiction_response.py | 6 | Contradiction disclosure in prompts, safe fallback behavior, infra error priority |
| test_documents.py | 12 | Upload (valid PDF/DOCX/TXT), extension rejection, content mismatch, empty file, list/get visibility |
| test_embeddings.py | 6 | Local hash provider determinism, dimensions, normalization, clean failure path for sentence-transformers |
| test_evaluation_metrics.py | 19 | Every metric function (REAL and PROXY labeled) |
| test_extraction.py | 12 | PDF pages, scanned PDF OCR fallback, corrupt PDF, DOCX headings+tables, PPTX slides+notes, XLSX, TXT, image OCR, chunks endpoint visibility, reindex, embedded chunks |
| test_health.py | 2 | /api/health, root / |
| test_llm_providers.py | 8 | Template provider behavior, clean-failure paths for Ollama/OpenAI-compatible/Gemini |
| test_permissions.py | 7 | Grant/list/revoke, Qdrant payload sync, unknown role 400 |
| test_rbac.py | 3 | require_role dependency allows/rejects |
| test_search.py | 5 | /api/search auth, content retrieval, cross-user isolation, ADMIN sees all, top_k bounds |
| test_vector_store.py | 7 | Collection idempotency, upsert+search, no-embedding skip, delete by document, auth filter enforcement, elevated role bypass, allowed_roles grant |
| TOTAL | 153 | |

### Comparison with documentation

PROJECT_DOCUMENTATION.md §12.2 states "153 passed expected". This matches actual. PASS.

README.md §8.9 states "94 tests should pass". MISMATCH: actual is 153.
README.md roadmap section mentions "151 passing tests". MISMATCH: actual is 153.

---

## 9. Gaps and Traps

### Unfinished / unused code

1. feedback table: Schema, ORM model (app/models/feedback.py), and migration are present. No endpoint, service, or test writes to it.
2. retrieval_logs table: Schema and ORM model exist. Relationship on QueryLog is defined but never populated in any service or endpoint.
3. permissions + role_permissions tables: Created in migration c8c2b6c3109a. No Permission rows ever created. RBAC model is coarse-grained (role-scoped document grants), not fine-grained.
4. Celery/Redis: Listed in requirements.txt and docker-compose.yml. Ingestion runs in FastAPI BackgroundTasks, not Celery. Redis provisioned but not used by any code path.
5. Empty placeholder folders: docs/, docker/, app/verification/, app/personalization/, app/explainability/ exist as directories with only __init__.py or are fully empty. Logic lives in app/agents/.
6. DocumentChunk.embedding column: Stores raw embedding vector in Postgres (ARRAY(Float)). Once Qdrant is wired up it is a debug/audit trail. This doubles storage compared to Qdrant-only.

### Inconsistencies between code and documentation

| Item | README says | Code/PROJECT_DOCUMENTATION says |
|------|------------|-------------------------------|
| Test count (§8.9) | "94 tests should pass" | 153 tests (verified by --collect-only) |
| Test count (roadmap) | "151 passing tests" | 153 tests |
| Postgres port in setup instructions | port 5432 (default) | backend/.env uses 5433; docker-compose maps 5433:5432 |
| Modality enum in README | text, table, image, chart | Code (enums.py) has: text, table, image, chart, scanned_document, presentation, spreadsheet |

### Behavioral traps

- No first-ADMIN bootstrap path: ADMIN cannot be self-assigned via any API. A direct DB write is required for the first admin.
- JWT logout is stateless: /logout endpoint exists and returns 200, but does not invalidate the token.
- Contradiction detection is numeric-only: Prose-level contradictions ("remote work is discouraged" vs "encouraged") are not caught.
- Small corpus + local_hash = poor retrieval selectivity: With 5 documents and bag-of-words embeddings, confidence scores are not representative of production behavior.
- ensure_can_modify() allows MANAGER to view but NOT to modify: MANAGER is in _ELEVATED_ROLES for visibility but not for is_admin check in ensure_can_modify(). This is designed behavior but easy to miss.

---

## 10. Environment Check

Run date: 2026-10-20T12:38 IST. All commands run against this machine.

| Component | Result | Details |
|-----------|--------|---------|
| Python | 3.12.1 OK | `python --version` → Python 3.12.1 |
| PostgreSQL client | 18.6 (client) | `psql --version` → psql (PostgreSQL) 18.6 |
| PostgreSQL server | 16.15 on port 5433 OK | `SELECT version()` → PostgreSQL 16.15 on x86_64-pc-linux-musl compiled by gcc (Alpine 15.2.0) 64-bit |
| Qdrant | v1.11.3 on port 6333 OK | GET http://localhost:6333/ → HTTP 200 {"version":"1.11.3"} |
| Tesseract | v5.4.0 OK | `tesseract --version` → tesseract v5.4.0.20240606 |
| Ollama | CLI present (0.34.4) but server NOT running | http://localhost:11434/ timed out |
| BGE model (BAAI/bge-small-en-v1.5) | AVAILABLE dim=384 OK | SentenceTransformer loaded successfully |

Active providers (JWT_SECRET redacted):
- EMBEDDING_PROVIDER=sentence_transformers (BGE model available — REAL embeddings possible)
- LLM_PROVIDER=ollama, LLM_MODEL=llama3.1 (server NOT running — will degrade to error message or template in tests)

Consequence for Phase 2: Real BGE embeddings can be used for ingestion and retrieval. LLM generation will degrade gracefully (test suite uses template provider). Evidence items requiring LLM-generated prose answers will show the template provider output or "Answer generation is currently unavailable".
