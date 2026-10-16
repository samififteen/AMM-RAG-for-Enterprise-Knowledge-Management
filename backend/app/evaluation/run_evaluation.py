"""
Evaluation harness (spec sections 17, 20, 21).

Run with:
    cd backend && source .venv/bin/activate
    python -m app.evaluation.run_evaluation

Ingests the sample documents in data/sample_documents/ through the real
extraction -> chunking -> embedding -> Qdrant pipeline (the same code
path production upload uses — this script just skips the HTTP upload
layer), runs every question in data/evaluation/dataset.json through
BOTH the baseline and amm_rag pipelines, computes the metrics in
metrics.py, and writes:

    data/evaluation/report.json  (machine-readable, full detail)
    data/evaluation/report.md    (human-readable summary + per-case table)

Uses whatever LLM_PROVIDER/EMBEDDING_PROVIDER is configured in .env —
the same honest-degradation behavior as the rest of the app. If a real
provider isn't reachable, the report says so explicitly (recorded
providers + a warning banner in report.md) rather than presenting
offline-fallback numbers as if they came from the spec-mandated
defaults.
"""
import json
import statistics
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.evaluation import metrics
from app.models.enums import DocumentStatus
from app.schemas.auth import UserRegister
from app.services import auth_service, document_service
from app.services.extraction_service import process_document_background
from app.services.llm.factory import get_llm_provider
from app.services.rag import amm_rag, baseline
from app.services.storage import delete_file

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent
SAMPLE_DOCS_DIR = PROJECT_ROOT / "data" / "sample_documents"
DATASET_PATH = PROJECT_ROOT / "data" / "evaluation" / "dataset.json"
REPORT_JSON_PATH = PROJECT_ROOT / "data" / "evaluation" / "report.json"
REPORT_MD_PATH = PROJECT_ROOT / "data" / "evaluation" / "report.md"

EVAL_USER_EMAIL = "evaluation-harness@amm-rag-eval.example.com"
EVAL_USER_PASSWORD = "evaluation-harness-not-a-real-account-1"


def _get_or_create_eval_user(db):
    user = auth_service.get_user_by_email(db, EVAL_USER_EMAIL)
    if user is not None:
        return user
    return auth_service.register_user(
        db,
        UserRegister(
            email=EVAL_USER_EMAIL,
            password=EVAL_USER_PASSWORD,
            full_name="Evaluation Harness",
        ),
    )


def _reset_eval_documents(db, user) -> None:
    """Clears documents from any previous run so each run starts from a
    clean, reproducible corpus rather than accumulating duplicates."""
    from app.retrieval.vector_store import VectorStoreError, get_vector_store

    for doc in document_service.list_documents_for_user(db, user):
        try:
            get_vector_store().delete_by_document(doc.id)
        except VectorStoreError:
            pass
        delete_file(doc.storage_path)
        document_service.delete_document(db, doc)


def _ingest_sample_document(db, user, file_path: Path):
    settings = get_settings()
    storage_root = Path(settings.STORAGE_DIR)
    storage_root.mkdir(parents=True, exist_ok=True)
    dest = storage_root / f"{uuid.uuid4().hex}{file_path.suffix}"
    dest.write_bytes(file_path.read_bytes())

    document = document_service.create_document(
        db,
        owner=user,
        file_name=file_path.name,
        file_type=file_path.suffix.lstrip("."),
        storage_path=str(dest),
        status_=DocumentStatus.UPLOADED.value,
    )
    process_document_background(document.id)
    db.refresh(document)
    return document


def _run_pipeline(pipeline_answer_fn, question: str, user, top_k: int = 3):
    start = time.perf_counter()
    result = pipeline_answer_fn(question, user, top_k=top_k)
    latency_ms = int((time.perf_counter() - start) * 1000)
    return result, latency_ms


def _evaluate_case(case: dict, user) -> dict:
    question = case["question"]
    expected_doc = case.get("expected_document")
    expected_keywords = case.get("expected_answer_keywords", [])

    baseline_result, baseline_latency = _run_pipeline(baseline.answer_query, question, user)
    baseline_citations = [c.to_dict() for c in baseline_result.citations]

    amm_result, amm_latency = _run_pipeline(amm_rag.answer_query, question, user)
    amm_citations = amm_result.citations
    amm_answer_withheld = any(step.get("agent") == "safe_fallback" for step in amm_result.agent_trace)
    # Retrieval quality and the answer/withhold decision are different
    # questions: a low-confidence query can correctly retrieve the right
    # chunk and then correctly decline to cite it (spec section 4).
    # Measuring "retrieval precision/recall" from `citations` alone would
    # conflate "retrieval failed" with "the system responsibly withheld
    # a weak match" — this was a real bug caught by an early run of this
    # harness (see the README's evaluation-harness notes), fixed by
    # scoring retrieval from the raw retrieved set instead. Exception:
    # for a case with no expected document at all (there's genuinely no
    # relevant source in the corpus), Qdrant's nearest-neighbor search
    # always returns *something* regardless of true relevance — there's
    # no similarity threshold applied — so raw retrieval is never
    # meaningfully "empty" there. What actually matters for that case is
    # whether the final *citations* stayed empty, i.e. the system didn't
    # fabricate a source; so that one case scores from citations instead.
    amm_retrieved = amm_citations if expected_doc is None else amm_result.retrieved_results

    def _score(
        citations: list[dict], answer: str, retrieved_for_recall: list[dict], answer_was_withheld: bool = False
    ) -> dict:
        return {
            "retrieval_precision": round(metrics.retrieval_precision(retrieved_for_recall, expected_doc), 3),
            "retrieval_recall_hit": metrics.retrieval_recall_hit(retrieved_for_recall, expected_doc),
            "citation_correctness": round(metrics.citation_correctness(citations, expected_doc), 3),
            "answer_relevance_proxy": round(metrics.answer_relevance_proxy(answer, expected_keywords), 3),
            "hallucination_flag_proxy": metrics.hallucination_flag_proxy(citations, answer, answer_was_withheld),
        }

    return {
        "id": case["id"],
        "question": question,
        "expected_document": expected_doc,
        "expects_contradiction": case.get("expects_contradiction", False),
        "expects_no_evidence": case.get("expects_no_evidence", False),
        "baseline": {
            "answer": baseline_result.answer,
            "citations": baseline_citations,
            "latency_ms": baseline_latency,
            **_score(baseline_citations, baseline_result.answer, baseline_citations),
        },
        "amm_rag": {
            "answer": amm_result.answer,
            "citations": amm_citations,
            "retrieved_count": len(amm_retrieved),
            "answer_withheld": amm_answer_withheld,
            "confidence_score": amm_result.confidence_score,
            "evidence_quality": amm_result.evidence_quality,
            "contradictions": amm_result.explanation.get("contradictions", []),
            "latency_ms": amm_latency,
            **_score(amm_citations, amm_result.answer, amm_retrieved, amm_answer_withheld),
        },
    }


def _aggregate(case_results: list[dict]) -> dict:
    summary: dict = {}
    for pipeline_name in ("baseline", "amm_rag"):
        precisions = [c[pipeline_name]["retrieval_precision"] for c in case_results]
        recall_hits = [c[pipeline_name]["retrieval_recall_hit"] for c in case_results]
        relevances = [c[pipeline_name]["answer_relevance_proxy"] for c in case_results]
        latencies = [c[pipeline_name]["latency_ms"] for c in case_results]
        hallucinations = [c[pipeline_name]["hallucination_flag_proxy"] for c in case_results]

        summary[pipeline_name] = {
            "avg_retrieval_precision": round(statistics.mean(precisions), 3),
            "retrieval_recall_at_k": round(sum(recall_hits) / len(recall_hits), 3),
            "avg_citation_correctness": round(statistics.mean(precisions), 3),
            "avg_answer_relevance_proxy": round(statistics.mean(relevances), 3),
            "avg_latency_ms": round(statistics.mean(latencies), 1),
            "hallucination_rate_proxy": round(sum(hallucinations) / len(hallucinations), 3),
        }

    amm_confidences = [c["amm_rag"]["confidence_score"] for c in case_results]
    amm_correctness = [c["amm_rag"]["retrieval_recall_hit"] for c in case_results]
    summary["amm_rag"]["confidence_calibration"] = metrics.confidence_calibration(
        amm_confidences, amm_correctness
    )
    summary["amm_rag"]["contradiction_cases_detected"] = sum(
        1 for c in case_results if c["amm_rag"]["contradictions"]
    )
    summary["amm_rag"]["contradiction_cases_expected"] = sum(
        1 for c in case_results if c["expects_contradiction"]
    )
    return summary


def _write_markdown_report(dataset: list[dict], case_results: list[dict], summary: dict, providers: dict) -> str:
    lines = [
        "# AMM-RAG Evaluation Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Dataset: {len(dataset)} cases ({DATASET_PATH.relative_to(PROJECT_ROOT)})",
        f"Providers used for this run: EMBEDDING_PROVIDER={providers['embedding']}, LLM_PROVIDER={providers['llm']}",
    ]
    if providers["embedding"] == "local_hash" or providers["llm"] == "template":
        lines.append(
            "\n> **Note:** this run used an offline fallback provider (see the README's "
            "Phase 5/7 notes) — numbers below reflect that provider's weaker retrieval/"
            "generation quality, not the spec-mandated defaults "
            "(`sentence_transformers` / `ollama`). Re-run with those configured and "
            "reachable for representative numbers."
        )

    lines += [
        "",
        "## Summary: baseline vs. amm_rag",
        "",
        "> **Reading this table**: `retrieval precision`/`recall@k` measure "
        "whether the right document was *found* at all — for amm_rag this is "
        "measured from the raw retrieved set, before its confidence gate. "
        "`citation correctness` measures whether the *final answer* actually "
        "cited it — for amm_rag these can differ: a correct retrieval "
        "followed by a low-confidence withheld answer scores well on "
        "retrieval but zero on that specific citation, and that's a "
        "deliberate, correct trade-off (spec section 4), not a retrieval "
        "failure.",
        "",
        "| Metric | baseline | amm_rag |",
        "|---|---|---|",
    ]
    metric_labels = [
        ("avg_retrieval_precision", "Avg. retrieval precision (real)"),
        ("retrieval_recall_at_k", "Retrieval recall@k (real)"),
        ("avg_citation_correctness", "Avg. citation correctness (real)"),
        ("avg_answer_relevance_proxy", "Avg. answer relevance (proxy)"),
        ("hallucination_rate_proxy", "Hallucination rate (proxy)"),
        ("avg_latency_ms", "Avg. latency (ms)"),
    ]
    for key, label in metric_labels:
        lines.append(f"| {label} | {summary['baseline'][key]} | {summary['amm_rag'][key]} |")

    calib = summary["amm_rag"]["confidence_calibration"]
    lines += [
        "",
        "## amm_rag confidence calibration",
        "",
        f"- Avg. confidence when the expected document was retrieved (correct): "
        f"{calib['avg_confidence_when_correct']} (n={calib['n_correct']})",
        f"- Avg. confidence when it was not (incorrect): "
        f"{calib['avg_confidence_when_incorrect']} (n={calib['n_incorrect']})",
        "",
        "## Contradiction detection",
        "",
        f"- Cases expecting a detected contradiction: {summary['amm_rag']['contradiction_cases_expected']}",
        f"- Cases where a contradiction was actually detected: {summary['amm_rag']['contradiction_cases_detected']}",
        "",
        "## Per-case detail",
        "",
        "| ID | Question | baseline recall hit | amm_rag recall hit | amm_rag confidence | amm_rag quality |",
        "|---|---|---|---|---|---|",
    ]
    for c in case_results:
        lines.append(
            f"| {c['id']} | {c['question'][:60]} | {c['baseline']['retrieval_recall_hit']} | "
            f"{c['amm_rag']['retrieval_recall_hit']} | {c['amm_rag']['confidence_score']} | "
            f"{c['amm_rag']['evidence_quality']} |"
        )

    return "\n".join(lines) + "\n"


def run() -> dict:
    settings = get_settings()
    dataset = json.loads(DATASET_PATH.read_text())

    db = SessionLocal()
    try:
        user = _get_or_create_eval_user(db)
        _reset_eval_documents(db, user)

        for file_path in sorted(SAMPLE_DOCS_DIR.glob("*.txt")):
            _ingest_sample_document(db, user, file_path)

        case_results = [_evaluate_case(case, user) for case in dataset]
        summary = _aggregate(case_results)

        try:
            llm_name = get_llm_provider().name()
        except Exception:  # noqa: BLE001
            llm_name = settings.LLM_PROVIDER

        providers = {"embedding": settings.EMBEDDING_PROVIDER, "llm": llm_name}
        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "providers": providers,
            "summary": summary,
            "cases": case_results,
        }

        REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_JSON_PATH.write_text(json.dumps(report, indent=2, default=str))
        REPORT_MD_PATH.write_text(_write_markdown_report(dataset, case_results, summary, providers))

        return report
    finally:
        db.close()


def _print_summary(report: dict) -> None:
    print(f"Providers: {report['providers']}")
    print()
    print(f"{'metric':<32} {'baseline':>10} {'amm_rag':>10}")
    for key in (
        "avg_retrieval_precision", "retrieval_recall_at_k", "avg_citation_correctness",
        "avg_answer_relevance_proxy", "hallucination_rate_proxy", "avg_latency_ms",
    ):
        print(f"{key:<32} {report['summary']['baseline'][key]!s:>10} {report['summary']['amm_rag'][key]!s:>10}")
    print()
    print(f"Reports written to:\n  {REPORT_JSON_PATH}\n  {REPORT_MD_PATH}")


if __name__ == "__main__":
    _print_summary(run())
