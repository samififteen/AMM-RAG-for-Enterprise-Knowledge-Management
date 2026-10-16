"""
Agent 7: Explainability (spec sections 6 and 11).

Compiles what the UI's "Why this answer?" panel needs — confidence,
sources, modalities searched, retrieval strategy, verification status —
from state that every earlier agent already populated. Deliberately
exposes only structured, auditable metadata (spec: "Do NOT expose hidden
chain-of-thought... use concise reasoning summaries") — `agent_trace`
entries are one-line summaries per node, not raw prompts or LLM output.
"""
import time

from app.agents.state import RAGState


def explainability_node(state: RAGState) -> dict:
    start = time.perf_counter()
    results = state.get("retrieved_results", [])

    explanation = {
        "confidence_score": state.get("confidence_score", 0.0),
        "evidence_quality": state.get("evidence_quality", "low"),
        "verification_reason": state.get("verification_reason", ""),
        "retrieval_strategy": state.get("retrieval_strategy", "dense_vector"),
        "retrieval_attempts": state.get("retrieval_attempts", 1),
        "modalities_searched": state.get("required_modalities", []),
        "num_supporting_sources": len(results),
        "distinct_documents": len({r["document_id"] for r in results}) if results else 0,
        "contradictions": state.get("contradictions", []),
        "intent": state.get("intent"),
    }

    latency_ms = int((time.perf_counter() - start) * 1000)
    return {
        "explanation": explanation,
        "agent_trace": [{
            "agent": "explainability",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": "compiled explanation metadata",
        }],
    }
