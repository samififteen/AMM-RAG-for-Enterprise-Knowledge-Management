# 07c — reproducibility of the REAL metrics (two consecutive runs, real providers)

CMD (cwd backend): `.venv/Scripts/python.exe -m app.evaluation.run_evaluation`
Run 1: 2026-10-20 18:32 (`07_eval_run1.log`, report `07a_report_run1.json`)
Run 2: 2026-10-20 18:52 (`07_eval_run2.log`, report `07b_report_run2.json`)

Both runs used the configured REAL providers:
`EMBEDDING_PROVIDER=sentence_transformers` (BAAI/bge-small-en-v1.5) and
`LLM_PROVIDER=ollama:llama3.1`.

| Metric | Label | Run 1 base | Run 2 base | Run 1 amm_rag | Run 2 amm_rag |
|---|---|---|---|---|---|
| Avg. retrieval precision | REAL | 0.5 | 0.5 | 0.291 | 0.291 |
| Retrieval recall@k | REAL | 0.875 | 0.875 | 0.75 | 0.75 |
| Avg. citation correctness | REAL | 0.5 | 0.5 | 0.291 | 0.291 |
| Avg. answer relevance | PROXY | 0.896 | 0.854 | 0.562 | 0.562 |
| Hallucination rate | PROXY | 0.0 | 0.0 | 0.0 | 0.0 |
| Avg. latency (ms) | — | 6824 | 9875 | 4201.6 | 3916.9 |

**Conclusion:** all three REAL metrics are *bit-for-bit identical* across the two
runs (retrieval and citation scoring are deterministic functions of the retrieved
set; BGE embeddings are deterministic). The PROXY answer-relevance score moved
slightly for the baseline (0.896 → 0.854) because llama3.1's generated wording
varies between runs — that variance is itself honest evidence that the PROXY
metric depends on non-deterministic generation. Latency varies with CPU load.

## Comparison with the owner's earlier (offline-provider) results — for context only

The owner's earlier runs used the offline stand-ins (`local_hash` embeddings +
`template` LLM) and are preserved in `_originals_before_run/report_committed_version.json`
(generated 2026-10-04, the version on disk before this evidence session; note
`data/evaluation/report.json` is gitignored, so "committed version" means the
previous on-disk run, not a git object):

| Metric | offline baseline | offline amm_rag | REAL baseline | REAL amm_rag |
|---|---|---|---|---|
| Avg. retrieval precision | 0.375 | 0.438 | **0.5** | **0.291** |
| Retrieval recall@k | 0.75 | 0.875 | **0.875** | **0.75** |
| Avg. citation correctness | 0.375 | 0.438 | **0.5** | **0.291** |

**Flagged difference (as requested):** with REAL providers the ordering flips —
the baseline now scores *higher* than AMM-RAG on the REAL retrieval metrics.
Reading the per-case data, the mechanical reason is visible: AMM-RAG's adaptive
retrieval widens `top_k` on its medium-confidence retry (5 → 10), so its scored
retrieved set contains more chunks, more of them off-target, which lowers
precision; and its confidence gate withholds answers on the contradiction-heavy
leave questions, which lowers recall@k/citation correctness as scored here.
Whether that trade-off is good or bad is a paper-level judgement — the numbers
are reported exactly as computed, with the REAL/PROXY labels intact.
