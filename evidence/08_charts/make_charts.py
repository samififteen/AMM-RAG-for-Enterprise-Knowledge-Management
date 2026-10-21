"""08_charts — builds the five required charts with matplotlib ONLY, from saved
JSON (no hand-typed numbers):

  (a) 08a_real_metrics      REAL metrics, baseline vs amm_rag   (from 07 report.json)
  (b) 08b_proxy_metrics     PROXY metrics, separate chart       (from 07 report.json)
  (c) 08c_confidence_per_question   with 0.65 / 0.85 threshold lines (07 report.json)
  (d) 08d_confidence_signal_breakdown  weighted contribution per question
        (parsed from explanation.verification_reason in 06a_pipeline_results.json)
  (e) 08e_latency_per_question  baseline vs amm_rag, ms         (07 report.json)

Each chart is written as PNG (200 dpi) and SVG. Titles name the provider setup.
No smoothing, no reordering: questions keep dataset order.

Run: cd backend && .venv/Scripts/python.exe ../evidence/08_charts/make_charts.py
"""
import json
import pathlib
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent
EV = ROOT.parent
REPORT = json.loads((EV / "07_evaluation" / "07a_report_run1.json").read_text(encoding="utf-8"))
PIPE = json.loads((EV / "06_agent_pipeline" / "06a_pipeline_results.json").read_text(encoding="utf-8"))

prov = REPORT.get("providers", {})
PROVIDER_TITLE = (f"providers: EMBEDDING_PROVIDER={prov.get('embedding', '?')} "
                  f"(BAAI/bge-small-en-v1.5), LLM_PROVIDER={prov.get('llm', '?')}")


def emit(fig, name):
    fig.tight_layout()
    fig.savefig(ROOT / f"{name}.png", dpi=200)
    fig.savefig(ROOT / f"{name}.svg")
    plt.close(fig)
    print(f"wrote {name}.png (200 dpi) + {name}.svg")


B, A = "#7a8a99", "#2f7d6d"  # baseline grey, amm_rag verdigris

# (a) REAL metrics
s = REPORT["summary"]
real_keys = [("avg_retrieval_precision", "Retrieval precision"),
             ("retrieval_recall_at_k", "Recall@k (hit rate)"),
             ("avg_citation_correctness", "Citation correctness")]
fig, ax = plt.subplots(figsize=(8, 4.5))
xs = range(len(real_keys))
ax.bar([x - 0.2 for x in xs], [s["baseline"][k] for k, _ in real_keys], 0.4,
       label="baseline", color=B)
ax.bar([x + 0.2 for x in xs], [s["amm_rag"][k] for k, _ in real_keys], 0.4,
       label="AMM-RAG", color=A)
for x, (k, _) in zip(xs, real_keys):
    ax.text(x - 0.2, s["baseline"][k] + 0.015, f"{s['baseline'][k]:.3f}", ha="center", fontsize=8)
    ax.text(x + 0.2, s["amm_rag"][k] + 0.015, f"{s['amm_rag'][k]:.3f}", ha="center", fontsize=8)
ax.set_xticks(list(xs)); ax.set_xticklabels([l for _, l in real_keys])
ax.set_ylabel("score (0–1, computed from ground truth)")
ax.set_ylim(0, 1.1)
ax.set_title(f"REAL metrics — baseline vs AMM-RAG\n{PROVIDER_TITLE}")
ax.legend()
emit(fig, "08a_real_metrics")

# (b) PROXY metrics
proxy_keys = [("avg_answer_relevance_proxy", "Answer relevance (keyword proxy)"),
              ("hallucination_rate_proxy", "Hallucination rate (proxy, lower better)")]
fig, ax = plt.subplots(figsize=(7, 4.5))
xs = range(len(proxy_keys))
ax.bar([x - 0.2 for x in xs], [s["baseline"][k] for k, _ in proxy_keys], 0.4,
       label="baseline", color=B)
ax.bar([x + 0.2 for x in xs], [s["amm_rag"][k] for k, _ in proxy_keys], 0.4,
       label="AMM-RAG", color=A)
for x, (k, _) in zip(xs, proxy_keys):
    ax.text(x - 0.2, s["baseline"][k] + 0.015, f"{s['baseline'][k]:.3f}", ha="center", fontsize=8)
    ax.text(x + 0.2, s["amm_rag"][k] + 0.015, f"{s['amm_rag'][k]:.3f}", ha="center", fontsize=8)
ax.set_xticks(list(xs)); ax.set_xticklabels([l for _, l in proxy_keys], fontsize=8)
ax.set_ylabel("proxy score (0–1)")
ax.set_ylim(0, 1.1)
ax.set_title(f"PROXY metrics (not LLM-judged) — baseline vs AMM-RAG\n{PROVIDER_TITLE}")
ax.legend()
emit(fig, "08b_proxy_metrics")

# (c) confidence per question
cases = REPORT["cases"]
ids = [c["id"] for c in cases]
confs = [c["amm_rag"]["confidence_score"] for c in cases]
quals = [c["amm_rag"]["evidence_quality"] for c in cases]
qcolor = {"high": "#2f7d6d", "medium": "#c98a2b", "low": "#a44a3f"}
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.bar(range(len(ids)), confs, color=[qcolor.get(q, "#888888") for q in quals])
ax.axhline(0.85, color="#2f7d6d", linestyle="--", linewidth=1)
ax.axhline(0.65, color="#c98a2b", linestyle="--", linewidth=1)
ax.text(len(ids) - 0.4, 0.855, "high threshold 0.85", fontsize=8, ha="right", color="#2f7d6d")
ax.text(len(ids) - 0.4, 0.605, "medium threshold 0.65", fontsize=8, ha="right", color="#c98a2b")
ax.set_xticks(range(len(ids)))
ax.set_xticklabels(ids, rotation=30, ha="right", fontsize=8)
ax.set_ylabel("confidence score (0–1)")
ax.set_ylim(0, 1.05)
ax.set_title(f"AMM-RAG confidence per question (bar color = evidence quality)\n{PROVIDER_TITLE}")
emit(fig, "08c_confidence_per_question")

# (d) confidence signal breakdown (weighted contributions), from 06a
pat = re.compile(r"retrieval=(\d+(?:\.\d+)?).*agreement=(\d+(?:\.\d+)?).*"
                  r"source_quality=(\d+(?:\.\d+)?).*coverage=(\d+(?:\.\d+)?)")
rows = []
for row in PIPE:
    a = row["amm_rag"]["full_response"] or {}
    reason = (a.get("explanation") or {}).get("verification_reason", "")
    m = pat.search(reason)
    if m:
        r_, ag_, sq_, cv_ = map(float, m.groups())
        rows.append((row["id"], 0.35 * r_, 0.25 * ag_, 0.20 * sq_, 0.20 * cv_))
if rows:
    labels = [r[0] for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bottom = [0.0] * len(rows)
    for idx, (name, weight, color) in enumerate([
            ("0.35 × retrieval", 1, "#2f7d6d"), ("0.25 × agreement", 2, "#5b9b8b"),
            ("0.20 × source quality", 3, "#c98a2b"), ("0.20 × coverage", 4, "#a44a3f")]):
        vals = [r[weight] for r in rows]
        ax.bar(range(len(rows)), vals, 0.6, bottom=bottom, label=name, color=color)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("weighted contribution to confidence (0–1)")
    ax.set_title("AMM-RAG confidence signal breakdown per question "
                 "(weights from app/agents/verification.py)\n"
                 "source: explanation.verification_reason in 06a_pipeline_results.json")
    ax.legend(fontsize=8)
    emit(fig, "08d_confidence_signal_breakdown")
else:
    print("08d SKIPPED — verification_reason not found in 06a_pipeline_results.json")

# (e) latency per question
fig, ax = plt.subplots(figsize=(9, 4.5))
xs = range(len(cases))
ax.bar([x - 0.2 for x in xs], [c["baseline"]["latency_ms"] for c in cases], 0.4,
       label="baseline", color=B)
ax.bar([x + 0.2 for x in xs], [c["amm_rag"]["latency_ms"] for c in cases], 0.4,
       label="AMM-RAG", color=A)
ax.set_xticks(list(xs))
ax.set_xticklabels([c["id"] for c in cases], rotation=30, ha="right", fontsize=8)
ax.set_ylabel("latency (ms, in-process pipeline time)")
ax.set_title(f"Per-question latency — baseline vs AMM-RAG\n{PROVIDER_TITLE}")
ax.legend()
emit(fig, "08e_latency_per_question")
