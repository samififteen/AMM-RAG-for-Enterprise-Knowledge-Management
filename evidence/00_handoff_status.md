# 00_handoff_status.md — evidence folder audit at takeover

Audited: 2026-10-20 (evening) by the takeover agent.
Source state verified clean via git (see `CHANGES_BY_PREVIOUS_AGENT.md`):
**no source changes by the previous agent**, so no evidence file carries a
"source modified" NOTE.

Legend: **OK** = complete and re-verified · **PARTIAL** = real but missing
required pieces · **DEFECTIVE** = real but broken/suspicious in form ·
**MISSING** = not produced.

| # | Item | State at takeover | Action taken |
|---|---|---|---|
| — | `00_backend_understanding.md`, `00_proof_plan.md` | OK (committed by owner in 451d794) | Kept |
| 01 | Environment versions + provider status | PARTIAL — real, but says "Ollama server NOT running" (it IS running now with llama3.1); no `source_change_check.txt` | Re-verified & extended |
| 02 | `pytest -v` full output (161 passed) | PARTIAL — file is real-looking, but no command recorded at the top; missing collect-only, per-file table, subset runs | Re-run fully with provenance headers |
| 03 | Database evidence (alembic, \dt, roles, schemas) | PARTIAL — has alembic current/history, \dt, roles, \d+ documents/chunks/query_logs, row counts; missing \d+ messages/verification_results/agent_executions and real rows after the pipeline ran | Extended + final snapshot appended |
| 04 | Ingestion: 5 uploads, validation proofs, chunks | PARTIAL — uploads/status/chunks/validation (bad ext 400, empty 400, mismatch → FAILED) real; missing inputs/ (table PDF, table DOCX, notes PPTX, XLSX, PNG), OCR proof, oversized-file proof, Qdrant point payloads without vectors; `04h_ingest_user.json` stores a token+password (secret hygiene) | Missing pieces added; token/password file replaced (doc-ids only) |
| 05 | Access control | DEFECTIVE — `05_access_control.json` contains **two concatenated JSON documents** (first run used wrong grant field `role_name` → 422, then a corrected run was appended); also missing Qdrant `allowed_roles` before/after | Quarantined to `_quarantine/`, re-run cleanly with Qdrant payload proof |
| 06 | Agent pipeline | DEFECTIVE — script crashed on q1 (`TypeError: unsupported format string passed to NoneType.__format__` at `_pipeline.py:72`, confidence was None on a withheld answer); only a partial log exists, no JSON, no mermaid, no conversations proof | Quarantined, re-run with a fixed script saving full JSON for both pipelines |
| 07 | Evaluation | MISSING (empty folder) | Run `python -m app.evaluation.run_evaluation` (twice, for REAL-metric reproducibility), copy report.json/md |
| 08 | Charts | MISSING | `make_charts.py` from saved JSON; 5 charts, PNG 200 dpi + SVG |
| 09 | Frontend screenshots | MISSING (optional) | Attempted if npm build + Playwright work |
| — | `CHANGES_BY_PREVIOUS_AGENT.md` | MISSING | Written (Step 0) |
| — | `MANIFEST.md`, `README.md` | MISSING | Written at the end |
| — | `01_environment/source_change_check.txt` | MISSING | Written |

## Quarantine log

| File | Why |
|---|---|
| `_quarantine/05_access_control.json` | Malformed: two JSON objects concatenated; first half records a FAILED grant (HTTP 422, wrong field name), so its "after grant" rows (0 results, 404) contradict the corrected half. Content kept for honesty; superseded by a clean re-run. |
| `_quarantine/05_user_tokens.json` | Stores live JWTs and plaintext passwords of throwaway local users — secret-hygiene violation per ground rules; superseded by a re-run that stores no credentials. |
| `_quarantine/04h_ingest_user.json` | Same: stored token + password. Superseded by a file with document ids only. |
| `_quarantine/06_pipeline_run.log` | Crash log from the failed pipeline run (kept as the honest record of the failure). |
| `_quarantine/_pipeline.py` | The script that crashed (line 72 format-string bug); replaced by a fixed script. |
| `_quarantine/09e_chat_evidence_panel_DUPLICATE_OF_09d.png` | Found in the final manifest audit (2026-10-21): `09e_chat_evidence_panel.png` was **byte-identical** to `09d_chat_withheld.png` (sha `40589060…`). Root cause: the first run's selector `.card.cursor-pointer` matched 0 nodes — the assistant bubble's class is `cursor-pointer rounded-2xl`, there is no `card` class — so the click never fired and the screenshot captured the same frame (the panel was already open because the chat auto-selects the new answer). Kept for honesty; `09e` re-captured properly with `_09e_panel.js` (two answers sent, first bubble clicked back, panel verified by OCR). Run-log entry in `09_frontend/09_screenshots_run.log`. |

## Notes on numbers that differ from the handoff baseline

- **161 tests / 21 test files / 7 migrations** on disk — the handoff baseline
  (151/18/6) matches git commit `45e461d` (the remote repo state). The delta
  is the owner's own commit `451d794` (2026-10-20 13:54) adding the two new
  features (Explain endpoint + live ingestion progress) with their tests.
  Not caused by the previous agent — proven in `CHANGES_BY_PREVIOUS_AGENT.md`.
