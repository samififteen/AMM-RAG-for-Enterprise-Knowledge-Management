# evidence/ — what each folder proves, and the honest limits

All of this was produced by commands actually run against this codebase on
2026-10-20 (afternoon/evening), on this machine. Every raw file starts with
(or sits next to) the command that made it; the run scripts (`_*.py`,
`_*.js`) are kept beside their outputs so anything can be re-run. Charts are
generated from the saved JSON by `08_charts/make_charts.py` — nothing is
hand-typed. `MANIFEST.md` lists every file with its SHA-256.

**Source integrity:** the previous agent (Antigravity) made **no source
changes** — proven with git in `CHANGES_BY_PREVIOUS_AGENT.md`. Its partial
evidence was verified, and the defective pieces were quarantined in
`_quarantine/` (see `00_handoff_status.md` for why).

| Folder | What it proves |
|---|---|
| `00_backend_understanding.md`, `00_proof_plan.md` | The previous agent's architecture reading and proof plan (kept; produced before this session) |
| `00_handoff_status.md` | Item-by-item state of the evidence folder at takeover, and what was done about each gap |
| `CHANGES_BY_PREVIOUS_AGENT.md` | Step 0 audit: git-based proof that no tracked source file was modified; the 151→161 test / 6→7 migration delta is the owner's own feature commit `451d794` |
| `01_environment/` | Python 3.12.1, pinned packages, PostgreSQL 16.15, Qdrant 1.11.3 (+ `/healthz`), Tesseract 5.4.0, Ollama 0.40.6 **with llama3.1 pulled**, active providers (real: BGE + llama3.1; secrets redacted), live `/api/health`, Docker containers. `source_change_check.txt` ties the code state to the Step 0 audit |
| `02_tests/` | The full `pytest -v` run (**161 passed**, exit 0), `--collect-only` (161 collected), a per-file count table vs. the 151-test baseline (delta = +7 chat +3 documents, the two new features), 8 separate per-area runs (auth 11, rbac 3, permissions 7, agents 16, contradiction detection 9, vector store 7, extraction 12, chat 19 — all green), and a final `pytest -q` recount |
| `03_database/` | Alembic at head (`e3f1a2b4c5d6`, 7 migrations in order), all 15 tables listed, `\d+` of documents / document_chunks / query_logs / messages / verification_results / agent_executions, the 6 seeded roles, and a final row-count snapshot: `feedback`, `retrieval_logs`, `permissions`, `role_permissions`, `document_permissions` all **0 rows**; real chunk/message/query rows (truncated to 80 chars) |
| `04_ingestion/` | The 5 sample docs uploaded as a registered EMPLOYEE and reaching COMPLETED with chunk counts; validation proofs (bad extension → 400, empty file → 400, PDF containing plain text → **201 then FAILED document** with a note, 51 MiB file → 413); real small inputs in `inputs/` (table PDF, table DOCX, notes PPTX, 2-sheet XLSX, text PNG, scanned-style PDF) each ingested with the right modality; **OCR proof** (Tesseract read pixel-only text into chunks, from both the PNG and the scanned PDF); Qdrant collection info (384-dim, Cosine, payload indexes on owner_id/document_id/allowed_roles) and real point payloads without vectors |
| `05_access_control/` | Four users (owner EMPLOYEE, other EMPLOYEE, ADMIN, MANAGER): the other user gets **404** on GET and **0 search results** and a **withheld chat answer** before the grant; after an ADMIN grant → 200, 3 search hits, a real llama3.1 answer citing the document (with the medium-confidence retry visible: top_k 5 → 10); after revoke → 404/0 again; **Qdrant `allowed_roles` payload: `[] → ["EMPLOYEE"] → []`**; MANAGER sees everything but gets 403 on delete, reindex and grant; non-admin gets 403 on `/api/admin/users` |
| `06_agent_pipeline/` | All 8 evaluation questions through **both** pipelines via the live API with full JSON saved (`06a`); a per-question table built by script (`06d`) showing: safe_fallback reached (5 questions, no LLM call — wall time ~200 ms), response_generation reached (3 questions, seconds), **high confidence reached** (0.865 on q8), the **medium retry** (attempt 2, top_k doubled) on q3/q4, and the **contradiction flag** on the leave questions; the real compiled LangGraph as mermaid (`06b`, exported via `get_graph().draw_mermaid()`); conversation persistence (`06c`: 16 → 18 ordered messages, follow-up in the same thread, other user gets 404) |
| `07_evaluation/` | `python -m app.evaluation.run_evaluation` run **twice** with REAL providers (`07a`/`07b` reports + logs) and a reproducibility comparison (`07c`): the three REAL metrics are bit-for-bit identical across runs; the PROXY relevance score moves with llama3.1's wording. `_originals_before_run/` keeps the pre-session offline-provider report for context |
| `08_charts/` | Five charts (PNG 200 dpi + SVG each), all built by `make_charts.py` from the saved JSON: REAL metrics, PROXY metrics (separate chart), confidence per question with the 0.65/0.85 lines, the weighted confidence-signal breakdown, and per-question latency |
| `09_frontend/` | Real Playwright screenshots of the production build: login, register, documents, a **withheld answer that discloses the 20-vs-15-day contradiction** in the UI, the "Why this answer?" evidence panel, a real llama3.1 answer with citations, and the admin dashboard with live stats. Content verified by OCR of the PNGs, not by assumption |
| `10_figures/` | The five paper figures (fig1–fig5, PNG 200 dpi + SVG), each built by `make_figures.py` from saved JSON: format matrix (7/7 accepted formats, 04k+04d), evaluation precision + latency per question with REAL labels (07a), a **real 25-concurrent-request DB stress test** run against the live API (`_10_stress.py` → 10a: 25/25 OK, avg 2,614 ms), the architecture diagram (real component + LangGraph node names only), and the chunk-size distribution vs the configured 1000-char limit (10b: 1,758 chunks, max 999, 0 over limit) |
| `_quarantine/` | Defective artifacts kept for honesty: the previous agent's concatenated 05 JSON (a failed 422 run + a corrected run glued together), its credential-storing token files, the crashed 06 pipeline script + crash log, and the first run's `09e` screenshot — caught in the final manifest audit as byte-identical to `09d` because the click selector matched nothing; `09e` was re-captured with a corrected script (`_09e_panel.js`), see `00_handoff_status.md` |

## Honest limits

1. **Small corpus.** 5 synthetic sample documents (+ the owner's two uploaded
   PDFs) — retrieval selectivity is a property of this demo, not of the method.
2. **8 evaluation questions.** The dataset is `data/evaluation/dataset.json`.
3. **Offline stand-ins in tests.** The 161-test suite runs with
   `local_hash` embeddings + `template` LLM (deterministic stand-ins, explicitly
   non-AI). All *live* evidence (04–09) used the real providers.
4. **PROXY metrics are keyword/citation proxies**, labelled as such
   (`app/evaluation/metrics.py`) — not LLM-judged.
5. **With real providers, baseline beat AMM-RAG on the REAL retrieval metrics**
   in both runs (see `07_evaluation/07c_reproducibility.md` for the numbers and
   the mechanical reason). The earlier offline-provider ordering was the
   opposite. Both are reported; neither is hidden.
6. **q8 ("dress code", absent from the corpus) reached HIGH confidence and an
   answer** in the 06 run: Qdrant's nearest-neighbour search has no similarity
   threshold, so with this small corpus it returned confidently-scored but
   off-topic chunks. The evaluation harness catches this case (it expects
   zero citations); the API itself did not refuse. Real finding, kept.
7. **The evaluation harness resets only the evaluation user's documents**
   (`_reset_eval_documents` in `run_evaluation.py` deletes that user's rows and
   their Qdrant points, then re-ingests the 5 sample files). Other users'
   documents are untouched. `data/evaluation/report.json` is gitignored, so
   re-running it does not dirty the repository.
8. **Synchronous Explain / answer generation.** llama3.1 on CPU takes ~4–10 s
   per call; nothing is streamed or cached server-side.
9. **Full-stack `docker compose up --build` was not exercised** — the backend
   and frontend were run natively (uvicorn on :8000, `next start` on :3000).
10. **matplotlib 3.11.2 was installed into `backend/.venv` solely to render the
    08 charts.** It is not a project dependency and is not in
    `requirements.txt`.
11. **Playwright (`playwright-core`) was installed with `--no-save`** under
    `frontend/node_modules` for the 09 screenshots; `package.json` /
    `package-lock.json` are unchanged.
12. **The 10_figures stress test is one 25-request run against one read
    endpoint** (`GET /api/documents`), sequential runs only — it shows the
    connection pool held under that load, not general load behaviour. Figure 4
    is a code-derived diagram (real component and compiled LangGraph node
    names), not captured output.
