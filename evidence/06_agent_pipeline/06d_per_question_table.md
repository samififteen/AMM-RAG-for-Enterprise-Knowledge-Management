# 06d_per_question_table.md

CMD: built by script `_06_pipeline.py` directly from `06a_pipeline_results.json` (no hand typing).
Providers: embeddings=BAAI/bge-small-en-v1.5 (sentence_transformers), LLM=ollama:llama3.1 — REAL.

| Q | Question | Pipeline | HTTP | Confidence | Quality | Citations | Contradictions | Route | Retry | Wall ms |
|---|---|---|---|---|---|---|---|---|---|---|
| q1_leave_days | How many days of annual leave are employees … | baseline | 200 | None | — | 5 | — | answer | — | 6134 |
| q1_leave_days | How many days of annual leave are employees … | amm_rag | 200 | 0.6309710380919918 | low | 0 | 1 | safe_fallback | yes | 201 |
| q2_remote_days | How many days per week can employees work re… | baseline | 200 | None | — | 5 | — | answer | — | 6568 |
| q2_remote_days | How many days per week can employees work re… | amm_rag | 200 | 0.5958937426896352 | low | 0 | 1 | safe_fallback | yes | 206 |
| q3_mfa | What is required for remote access authentic… | baseline | 200 | None | — | 5 | — | answer | — | 5679 |
| q3_mfa | What is required for remote access authentic… | amm_rag | 200 | 0.7575627226675887 | medium | 10 | 0 | response_generation | yes | 7102 |
| q4_revenue | What was the Q3 revenue?… | baseline | 200 | None | — | 5 | — | answer | — | 6054 |
| q4_revenue | What was the Q3 revenue?… | amm_rag | 200 | 0.7728869687570825 | medium | 4 | 0 | response_generation | yes | 7122 |
| q5_password | How often must passwords be changed?… | baseline | 200 | None | — | 5 | — | answer | — | 4971 |
| q5_password | How often must passwords be changed?… | amm_rag | 200 | 0.6324246301186417 | low | 0 | 1 | safe_fallback | yes | 169 |
| q6_carryover | How many days of leave can be carried over t… | baseline | 200 | None | — | 5 | — | answer | — | 10751 |
| q6_carryover | How many days of leave can be carried over t… | amm_rag | 200 | 0.6168372102370799 | low | 0 | 1 | safe_fallback | yes | 164 |
| q7_contradiction | What is the current annual leave entitlement… | baseline | 200 | None | — | 5 | — | answer | — | 7237 |
| q7_contradiction | What is the current annual leave entitlement… | amm_rag | 200 | 0.6197522629956401 | low | 0 | 1 | safe_fallback | yes | 196 |
| q8_no_evidence | What is the office dress code policy?… | baseline | 200 | None | — | 5 | — | answer | — | 5864 |
| q8_no_evidence | What is the office dress code policy?… | amm_rag | 200 | 0.8651470917389985 | high | 5 | 0 | response_generation | no | 5585 |

## Route coverage (computed, not asserted)
- safe_fallback reached: yes
- response_generation reached: yes
- high evidence quality reached: yes
- medium-confidence retry observed: yes
- contradiction flagged on leave-policy question: yes
- LLM-call proof: a safe_fallback row has wall latency in the low hundreds of ms (llama3.1 cold takes seconds — see the baseline/answer rows for comparison), and its agent_trace contains no response_generation step.
