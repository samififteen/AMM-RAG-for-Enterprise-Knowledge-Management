"""
The proposed AMM-RAG pipeline — invokes the LangGraph multi-agent graph
(app/agents/graph.py) and converts its final state into a typed result.
This is what `Message.pipeline="amm_rag"` and `QueryLog.pipeline="amm_rag"`
tag, as distinct from the Phase 7 baseline's "baseline" — exactly
the pairing spec section 21's evaluation needs to compare against.
"""
import time
from dataclasses import dataclass

from app.agents.graph import get_compiled_graph
from app.models.user import User

PIPELINE_NAME = "amm_rag"


@dataclass
class AmmRagAnswer:
    answer: str
    citations: list[dict]
    confidence_score: float
    evidence_quality: str
    explanation: dict
    agent_trace: list[dict]
    latency_ms: int
    llm_name: str
    intent: str | None
    required_modalities: list[str]
    # The full retrieved set *before* the confidence gate — `citations`
    # can be empty even when retrieval genuinely found the right chunk,
    # because a low-confidence result correctly withholds an answer
    # (spec section 4). Retrieval quality and the answer/withhold
    # decision are two different things to measure — this is what lets
    # a caller (notably app/evaluation/run_evaluation.py) tell them
    # apart instead of conflating "retrieval failed" with "the system
    # responsibly declined to cite a weak match."
    retrieved_results: list[dict]


def answer_query(query: str, user: User, top_k: int = 5) -> AmmRagAnswer:
    start = time.perf_counter()
    graph = get_compiled_graph()

    final_state = graph.invoke({
        "query": query,
        "user": user,
        "top_k": top_k,
        "retrieval_attempts": 0,
    })

    latency_ms = int((time.perf_counter() - start) * 1000)
    return AmmRagAnswer(
        answer=final_state.get("final_answer", ""),
        citations=final_state.get("citations", []),
        confidence_score=final_state.get("confidence_score", 0.0),
        evidence_quality=final_state.get("evidence_quality", "low"),
        explanation=final_state.get("explanation", {}),
        agent_trace=final_state.get("agent_trace", []),
        latency_ms=latency_ms,
        llm_name=final_state.get("llm_name", "unknown"),
        intent=final_state.get("intent"),
        required_modalities=final_state.get("required_modalities", []),
        retrieved_results=final_state.get("retrieved_results", []),
    )
