# AMM-RAG Evaluation Report

Generated: 2026-09-24T06:32:20.063823+00:00
Dataset: 8 cases (data/evaluation/dataset.json)
Providers used for this run: EMBEDDING_PROVIDER=local_hash, LLM_PROVIDER=template

> **Note:** this run used an offline fallback provider (see the README's Phase 5/7 notes) — numbers below reflect that provider's weaker retrieval/generation quality, not the spec-mandated defaults (`sentence_transformers` / `ollama`). Re-run with those configured and reachable for representative numbers.

## Summary: baseline vs. amm_rag

> **Reading this table**: `retrieval precision`/`recall@k` measure whether the right document was *found* at all — for amm_rag this is measured from the raw retrieved set, before its confidence gate. `citation correctness` measures whether the *final answer* actually cited it — for amm_rag these can differ: a correct retrieval followed by a low-confidence withheld answer scores well on retrieval but zero on that specific citation, and that's a deliberate, correct trade-off (spec section 4), not a retrieval failure.

| Metric | baseline | amm_rag |
|---|---|---|
| Avg. retrieval precision (real) | 0.375 | 0.438 |
| Retrieval recall@k (real) | 0.75 | 0.875 |
| Avg. citation correctness (real) | 0.375 | 0.438 |
| Avg. answer relevance (proxy) | 0.771 | 0.312 |
| Hallucination rate (proxy) | 0.0 | 0.0 |
| Avg. latency (ms) | 1.6 | 6.1 |

## amm_rag confidence calibration

- Avg. confidence when the expected document was retrieved (correct): 0.561 (n=7)
- Avg. confidence when it was not (incorrect): 0.0 (n=1)

## Contradiction detection

- Cases expecting a detected contradiction: 1
- Cases where a contradiction was actually detected: 3

## Per-case detail

| ID | Question | baseline recall hit | amm_rag recall hit | amm_rag confidence | amm_rag quality |
|---|---|---|---|---|---|
| q1_leave_days | How many days of annual leave are employees entitled to? | True | True | 0.5202333726569437 | low |
| q2_remote_days | How many days per week can employees work remotely? | True | True | 0.5833138216569174 | low |
| q3_mfa | What is required for remote access authentication? | False | True | 0.5883894061724273 | low |
| q4_revenue | What was the Q3 revenue? | True | False | 0.0 | low |
| q5_password_rotation | How often must passwords be changed? | True | True | 0.5987486603475247 | low |
| q6_leave_carryover | How many days of leave can be carried over to the next year? | True | True | 0.48870038174174346 | low |
| q7_contradiction_demo | What is the current annual leave entitlement? | True | True | 0.5164992524794808 | low |
| q8_no_evidence_demo | What is the office dress code policy? | False | True | 0.6337476911118847 | low |
