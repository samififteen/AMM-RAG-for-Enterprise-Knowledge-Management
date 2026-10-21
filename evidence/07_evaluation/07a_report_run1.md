# AMM-RAG Evaluation Report

Generated: 2026-10-20T13:04:26.871926+00:00
Dataset: 8 cases (data\evaluation\dataset.json)
Providers used for this run: EMBEDDING_PROVIDER=sentence_transformers, LLM_PROVIDER=ollama:llama3.1

## Summary: baseline vs. amm_rag

> **Reading this table**: `retrieval precision`/`recall@k` measure whether the right document was *found* at all — for amm_rag this is measured from the raw retrieved set, before its confidence gate. `citation correctness` measures whether the *final answer* actually cited it — for amm_rag these can differ: a correct retrieval followed by a low-confidence withheld answer scores well on retrieval but zero on that specific citation, and that's a deliberate, correct trade-off (spec section 4), not a retrieval failure.

| Metric | baseline | amm_rag |
|---|---|---|
| Avg. retrieval precision (real) | 0.5 | 0.291 |
| Retrieval recall@k (real) | 0.875 | 0.75 |
| Avg. citation correctness (real) | 0.5 | 0.291 |
| Avg. answer relevance (proxy) | 0.896 | 0.562 |
| Hallucination rate (proxy) | 0.0 | 0.0 |
| Avg. latency (ms) | 6824 | 4201.6 |

## amm_rag confidence calibration

- Avg. confidence when the expected document was retrieved (correct): 0.658 (n=6)
- Avg. confidence when it was not (incorrect): 0.442 (n=2)

## Contradiction detection

- Cases expecting a detected contradiction: 1
- Cases where a contradiction was actually detected: 5

## Per-case detail

| ID | Question | baseline recall hit | amm_rag recall hit | amm_rag confidence | amm_rag quality |
|---|---|---|---|---|---|
| q1_leave_days | How many days of annual leave are employees entitled to? | True | True | 0.6491912191800119 | low |
| q2_remote_days | How many days per week can employees work remotely? | True | True | 0.6622018445381418 | medium |
| q3_mfa | What is required for remote access authentication? | True | True | 0.7586245967676257 | medium |
| q4_revenue | What was the Q3 revenue? | True | False | 0.0 | low |
| q5_password_rotation | How often must passwords be changed? | True | True | 0.6266720221522465 | low |
| q6_leave_carryover | How many days of leave can be carried over to the next year? | True | True | 0.6277243067465336 | low |
| q7_contradiction_demo | What is the current annual leave entitlement? | True | True | 0.6219078067196738 | low |
| q8_no_evidence_demo | What is the office dress code policy? | False | False | 0.8843403874867994 | high |
