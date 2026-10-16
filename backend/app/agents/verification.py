"""
Agent 4: Evidence / Confidence Verification (spec sections 6, 8, and 9).

Confidence is computed from measurable retrieval signals — never an LLM
asked to rate its own confidence (spec section 8 explicitly rules that
out as uncalibrated). Formula and weights match spec section 8 exactly,
using the configurable weights already in Settings:

    confidence = W_RETRIEVAL   * retrieval_score
               + W_AGREEMENT   * evidence_agreement
               + W_SOURCE_QUAL * source_quality
               + W_COVERAGE    * answer_coverage
               - contradiction_penalty

Signal definitions (all computed from the actual retrieved results,
nothing hard-coded):
  - retrieval_score: mean similarity score of the retrieved chunks.
  - evidence_agreement: how tightly clustered the top scores are
    (1 - coefficient of variation) — several chunks scoring similarly
    well is a real (if crude) proxy for corroborating evidence; one
    strong hit trailed by weak ones is not.
  - source_quality: fraction of results coming from distinct documents
    — an answer supported by multiple different sources is more
    trustworthy than several chunks from a single one.
  - answer_coverage: how many results came back relative to a small,
    fixed target (min(top_k, 3)) rather than the raw requested top_k.
    Dividing by the raw top_k conflates "how big a budget was
    requested" with "how much evidence exists" — a retry that doubles
    top_k to 10 shouldn't make 3 solid corroborating chunks look like
    worse coverage than the first attempt's top_k=5 did. Three
    consistent, relevant chunks is treated as full coverage; requesting
    more doesn't raise the bar further.
  - contradiction_penalty: 0.15 per detected contradiction (see
    app/agents/contradiction_detection.py), capped at 0.5 so a couple
    of conflicting numeric claims meaningfully lower confidence without
    a large batch of them being able to force it all the way to zero
    regardless of how strong the rest of the evidence is.
"""
import statistics
import time

from app.agents.contradiction_detection import detect_contradictions
from app.agents.state import RAGState
from app.core.config import get_settings

settings = get_settings()

_COVERAGE_TARGET_CAP = 3
_PENALTY_PER_CONTRADICTION = 0.15
_MAX_CONTRADICTION_PENALTY = 0.5


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def compute_confidence(
    results: list[dict], top_k: int, contradictions: list[str] | None = None
) -> tuple[float, dict]:
    if not results:
        return 0.0, {
            "retrieval_score": 0.0, "evidence_agreement": 0.0,
            "source_quality": 0.0, "answer_coverage": 0.0, "contradiction_penalty": 0.0,
        }

    scores = [r["score"] for r in results]
    retrieval_score = _clamp01(statistics.mean(scores))

    if len(scores) == 1:
        evidence_agreement = _clamp01(scores[0])
    else:
        mean_score = statistics.mean(scores)
        stdev_score = statistics.pstdev(scores)
        coefficient_of_variation = (stdev_score / mean_score) if mean_score > 0 else 1.0
        evidence_agreement = _clamp01(1 - coefficient_of_variation)

    distinct_documents = len({r["document_id"] for r in results})
    source_quality = _clamp01(distinct_documents / len(results))

    coverage_target = min(top_k, _COVERAGE_TARGET_CAP) if top_k > 0 else _COVERAGE_TARGET_CAP
    answer_coverage = _clamp01(len(results) / coverage_target) if coverage_target > 0 else 0.0

    contradiction_penalty = min(
        _PENALTY_PER_CONTRADICTION * len(contradictions or []), _MAX_CONTRADICTION_PENALTY
    )

    confidence = (
        settings.CONFIDENCE_WEIGHT_RETRIEVAL * retrieval_score
        + settings.CONFIDENCE_WEIGHT_AGREEMENT * evidence_agreement
        + settings.CONFIDENCE_WEIGHT_SOURCE_QUALITY * source_quality
        + settings.CONFIDENCE_WEIGHT_COVERAGE * answer_coverage
        - contradiction_penalty
    )
    confidence = _clamp01(confidence)

    breakdown = {
        "retrieval_score": round(retrieval_score, 4),
        "evidence_agreement": round(evidence_agreement, 4),
        "source_quality": round(source_quality, 4),
        "answer_coverage": round(answer_coverage, 4),
        "contradiction_penalty": round(contradiction_penalty, 4),
    }
    return confidence, breakdown


def _quality_label(confidence: float) -> str:
    if confidence >= settings.CONFIDENCE_HIGH_THRESHOLD:
        return "high"
    if confidence >= settings.CONFIDENCE_MEDIUM_THRESHOLD:
        return "medium"
    return "low"


def evidence_verification_node(state: RAGState) -> dict:
    start = time.perf_counter()
    results = state.get("retrieved_results", [])

    contradictions = detect_contradictions(results) if len(results) > 1 else []
    confidence, breakdown = compute_confidence(results, state["top_k"], contradictions)
    quality = _quality_label(confidence)

    if state.get("retrieval_error"):
        reason = f"Retrieval could not run: {state['retrieval_error']}"
    elif not results:
        reason = "No matching evidence was found in the knowledge base."
    else:
        distinct_docs = len({r["document_id"] for r in results})
        reason = (
            f"{len(results)} chunk(s) from {distinct_docs} document(s); "
            f"retrieval={breakdown['retrieval_score']}, agreement={breakdown['evidence_agreement']}, "
            f"source_quality={breakdown['source_quality']}, coverage={breakdown['answer_coverage']}."
        )
        if contradictions:
            reason += f" {len(contradictions)} contradiction(s) detected across sources."

    latency_ms = int((time.perf_counter() - start) * 1000)
    return {
        "confidence_score": confidence,
        "evidence_quality": quality,
        "verification_reason": reason,
        "contradictions": contradictions,
        "agent_trace": [{
            "agent": "evidence_verification",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": f"confidence={round(confidence, 3)} ({quality})"
            + (f", {len(contradictions)} contradiction(s)" if contradictions else ""),
        }],
    }
