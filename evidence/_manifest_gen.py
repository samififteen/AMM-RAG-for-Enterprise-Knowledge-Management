"""Regenerate evidence/MANIFEST.md (table of every file: purpose, producing
command, mtime, size, SHA-256). Run from the project root:
    backend/.venv/Scripts/python.exe evidence/_manifest_gen.py
"""
import datetime
import hashlib
import pathlib

root = pathlib.Path("evidence")
OVR = {
 "CHANGES_BY_PREVIOUS_AGENT.md": "written by the takeover agent (git audit: status/diff/log/ls-tree/reflog)",
 "00_handoff_status.md": "written by the takeover agent (folder audit)",
 "README.md": "written by the takeover agent",
 "00_backend_understanding.md": "previous agent (Antigravity), committed by owner in 451d794",
 "00_proof_plan.md": "previous agent (Antigravity), committed by owner in 451d794",
 "01_environment/01a_env.md": "re-runs: python --version; pip list; psql; tesseract; ollama; curl :6333/:11434/:8000; docker ps",
 "01_environment/01b_pip_freeze.txt": "pip freeze (backend/.venv) - previous agent, values re-verified against pip list",
 "01_environment/01c_env_file_redacted.txt": "sed redaction of backend/.env (JWT_SECRET replaced)",
 "01_environment/source_change_check.txt": "git status/diff/log compared with the Step 0 audit (start and end of collection)",
 "02_tests/02a_pytest_verbose.txt": "cd backend && .venv/Scripts/python.exe -m pytest -v",
 "02_tests/02b_collect_only.txt": "cd backend && .venv/Scripts/python.exe -m pytest --collect-only -q",
 "02_tests/02c_subset_runs.txt": "8 separate runs: pytest tests/<file> -v (auth, rbac, permissions, agents, contradiction_detection, vector_store, extraction, chat)",
 "02_tests/02d_per_file_counts.md": "derived by script from 02b_collect_only.txt vs the owner's 151-test baseline",
 "02_tests/02e_final_pytest_q.txt": "cd backend && .venv/Scripts/python.exe -m pytest -q (final recount)",
 "02_tests/02_pytest_verbose.txt": "previous agent's pytest -v run (verified: same 161 passed)",
 "03_database/03_database.md": "previous agent: alembic current/history, table list, roles, \\d+ of 3 tables, row counts",
 "03_database/03b_table_schemas_missing.txt": "psql \\d+ messages / verification_results / agent_executions",
 "03_database/03c_final_rows_snapshot.txt": "psql row counts (all 14 tables) + document/chunk/message/query samples (80-char truncate)",
 "04_ingestion/04_ingest_run.log": "previous agent: _ingest.py (uploads + validation of the 5 sample docs)",
 "04_ingestion/04_reindex_run.log": "previous agent: _reindex.py",
 "04_ingestion/04k_format_matrix.json": "_04_extras.py: build+upload 6 real inputs, poll to COMPLETED, fetch chunks",
 "04_ingestion/04l_ocr_proof.json": "_04_extras.py: OCR proof (pixel-only text found in extracted chunks)",
 "04_ingestion/04m_reverification.json": "_04_extras.py: re-fetch the first run's 5 docs; compare chunk counts to 04d",
 "04_ingestion/04n_oversized_file.json": "_04_extras.py: 51 MiB upload -> HTTP 413, temp file deleted",
 "04_ingestion/04o_qdrant_collection_live.json": "qdrant_client.get_collection('enterprise_knowledge')",
 "04_ingestion/04o_qdrant_payloads_no_vectors.json": "qdrant_client.scroll(with_vectors=False), 3 real points",
 "04_ingestion/04_extras_run.log": "run log of _04_extras.py",
 "05_access_control/05_access_run.log": "run log of _05_access.py (clean re-run)",
 "05_access_control/05_access_control.json": "_05_access.py: GET/search/chat before+after grant+revoke, manager 403s, admin 403/200",
 "05_access_control/05b_probe_full.json": "_05_probe.py: full after-grant chat JSON + Qdrant allowed_roles filter proof",
 "06_agent_pipeline/06a_pipeline_results.json": "_06_pipeline.py: 8 questions x {baseline, amm_rag}, FULL response JSON each",
 "06_agent_pipeline/06b_langgraph_mermaid.md": "python -c 'from app.agents.graph import get_compiled_graph; ...draw_mermaid()'",
 "06_agent_pipeline/06c_conversations.json": "_06c_conversations.py: conversation list/detail + follow-up + 404 for other user",
 "06_agent_pipeline/06d_per_question_table.md": "built by _06_pipeline.py from 06a (no hand typing)",
 "06_agent_pipeline/06_pipeline_run.log": "run log of _06_pipeline.py",
 "07_evaluation/07_eval_run1.log": "python -m app.evaluation.run_evaluation (run 1 of 2)",
 "07_evaluation/07_eval_run2.log": "python -m app.evaluation.run_evaluation (run 2 of 2)",
 "07_evaluation/07a_report_run1.json": "copy of data/evaluation/report.json after run 1",
 "07_evaluation/07a_report_run1.md": "copy of data/evaluation/report.md after run 1",
 "07_evaluation/07b_report_run2.json": "copy of data/evaluation/report.json after run 2",
 "07_evaluation/07b_report_run2.md": "copy of data/evaluation/report.md after run 2",
 "07_evaluation/07c_reproducibility.md": "written by the takeover agent from 07a vs 07b",
 "07_evaluation/_originals_before_run/report_committed_version.json": "pre-session report.json (offline-provider run, 2026-10-04) copied before run 1",
 "07_evaluation/_originals_before_run/report_committed_version.md": "pre-session report.md (offline-provider run, 2026-10-04)",
 "08_charts/make_charts.py": "chart script (matplotlib only), reads 07a_report_run1.json + 06a_pipeline_results.json",
 "08_charts/08_charts_run.log": "run log of make_charts.py",
 "09_frontend/09_screenshots_run.log": "run log of _09_screenshots.js + the 09e re-run (_09e_panel.js)",
 "09_frontend/_09_screenshots.js": "Playwright script (playwright-core, --no-save) against :3000/:8000",
 "09_frontend/_09e_panel.js": "re-capture script for 09e with the corrected bubble selector, run against :3000/:8000",
 "09_frontend/_backend_8000.log": "nohup .venv/Scripts/python.exe -m uvicorn app.main:app :8000 (server log for the 09e re-run)",
 "09_frontend/_frontend_3000.log": "PORT=3000 nohup npm run start (server log for the 09e re-run)",
 "10_figures/_10_stress.py": "25-concurrent-request stress test against the live API (login in-memory, no token saved)",
 "10_figures/10a_db_stress.json": "_10_stress.py: 25 parallel GET /api/documents round-trips (status + latency each)",
 "10_figures/_10_chunk_sizes.py": "(cwd backend) SELECT length(content) FROM document_chunks JOIN documents (live DB)",
 "10_figures/10b_chunk_sizes.json": "_10_chunk_sizes.py: all chunk lengths + CHUNK_MAX_CHARS/OVERLAP from app.core.config",
 "10_figures/make_figures.py": "chart script (matplotlib only): reads 04k+04d, 07a, 10a, 10b -> renders fig1-fig5",
 "10_figures/10c_figures_run.log": "run log of make_figures.py (4 runs; layout fixes noted)",
 "09_frontend_build.log": "cd frontend && npm run build (EXIT 0, 9 routes)",
 "09_frontend_server.log": "cd frontend && PORT=3000 npm run start",
 "_manifest_gen.py": "this generator script",
}
FOLDER_DEFAULT = {
 "04_ingestion": "previous agent's _ingest.py / _reindex.py, or _04_extras.py (see filename)",
 "04_ingestion/inputs": "generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow)",
 "05_access_control": "script written and run by the takeover agent (see that folder's run log)",
 "06_agent_pipeline": "script written and run by the takeover agent (see that folder's run log)",
 "10_figures": "script written and run by the takeover agent (see 10c_figures_run.log)",
 "_quarantine": "moved there by the takeover agent (see 00_handoff_status.md quarantine log)",
}
# per-file rules applied before the folder defaults (charts, screenshots,
# the ingest/reindex split — these were previously mislabeled by the fallback)
def made_by(rel: str) -> str | None:
    if rel in OVR:
        return OVR[rel]
    if rel.startswith("08_charts/08") and rel.endswith((".png", ".svg")):
        return "make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json"
    if rel.startswith("10_figures/fig") and rel.endswith((".png", ".svg")):
        return "make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks)"
    if rel == "09_frontend/09e_chat_evidence_panel.png":
        return "_09e_panel.js (corrected selector re-capture; run log in 09_screenshots_run.log)"
    if rel.startswith("09_frontend/09") and rel.endswith(".png"):
        return "_09_screenshots.js (Playwright, production build on :3000)"
    if rel in ("04_ingestion/_ingest.py",) or rel.startswith("04_ingestion/04") and rel[15] <= "h":
        return "_ingest.py: register/login, 5 sample uploads, validation probes"
    if rel in ("04_ingestion/_reindex.py", "04_ingestion/04i_chunk_summary_after_reindex.json",
               "04_ingestion/04j_qdrant_collection.json"):
        return "_reindex.py: rebuild embeddings with BGE, re-check Qdrant"
    if rel == "_quarantine/09e_chat_evidence_panel_DUPLICATE_OF_09d.png":
        return "first _09_screenshots.js run: click selector matched 0 nodes, frame identical to 09d (kept for honesty)"
    return None

lines = [
    "# MANIFEST.md — every file in evidence/, its purpose, the command that made it, timestamp, SHA-256",
    "",
    "Generated: " + datetime.datetime.now().isoformat(timespec="seconds"),
    "Hash algorithm: SHA-256 (of the file content on disk at generation time).",
    "`MANIFEST.md` itself is not listed (it cannot contain its own final hash).",
    "",
    "| # | File | Made by (command / script) | Modified | Bytes | SHA-256 |",
    "|---|---|---|---|---|---|",
]
i = 0
for p in sorted(root.rglob("*")):
    if not p.is_file() or p.name == "MANIFEST.md":
        continue
    i += 1
    rel = p.relative_to(root).as_posix()
    made = made_by(rel)
    if made is None:
        made = FOLDER_DEFAULT.get(rel.rsplit("/", 1)[0] if "/" in rel else "", "")
        if not made:
            made = "previous agent's ingestion evidence run (see 04_ingest_run.log)"
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    mtime = datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
    lines.append(f"| {i} | `{rel}` | {made} | {mtime} | {p.stat().st_size} | `{h}` |")

lines += [
    "",
    "## Not tested or not reached",
    "",
    "- **Full-stack `docker compose up --build`** (backend + frontend images): not executed on this machine. The backend (uvicorn) and frontend (`next start` production build) were run natively; the three infra containers (Postgres/Qdrant/Redis) were run via Docker as usual.",
    "- **`gemini` and `openai_compatible` LLM providers against real endpoints:** not exercised (no API keys on this machine). Only their clean-failure paths are covered, by `test_llm_providers.py`.",
    "- **Celery/Redis async ingestion:** not wired in the code (ingestion uses FastAPI `BackgroundTasks`) — nothing to test.",
    "- **Server-side JWT revocation:** does not exist (stateless JWT by design).",
    "- **LLM-as-judge metrics:** not implemented; the answer-relevance and hallucination metrics are explicitly PROXY.",
    "- **Semantic (prose) contradiction detection:** not implemented; only numeric-claim conflicts are detected (this is what the 06/07 contradiction evidence shows).",
    "- **Feedback endpoints/UI:** the `feedback` table exists but is unused — verified 0 rows; no endpoint to test.",
    "- **Non-Chromium browsers:** the 09 screenshots were taken in Chromium only (the cached Playwright browser).",
    "- **Load/concurrency behaviour:** single-user sequential runs only.",
    "- **Earlier expectation \"high confidence may not be reachable\":** it WAS reached in this session (q8, confidence 0.865, with real BGE embeddings) — recorded in 06d rather than hidden, but it also exposed the no-similarity-threshold weakness described in README limit #6.",
    "",
    "## Note on file encodings",
    "",
    "Several `.log`/`.txt` files produced by running Python scripts from Git Bash on Windows are UTF-16LE (the Windows console codepage); they read correctly with `iconv -f UTF-16LE -t UTF-8` or in Windows editors. They are kept byte-exactly as produced — no post-editing.",
]
(root / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"MANIFEST.md regenerated: {i} files listed")
