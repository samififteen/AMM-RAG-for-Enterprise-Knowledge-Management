"""
The adaptive multi-agent RAG graph (spec section 7):

    START
      |
    Query Understanding
      |
    Modality Selection
      |
    Authorization Context
      |
    Adaptive Retrieval
      |
    Evidence Verification
      |
      +---- confidence high ----> Response Generation
      |
      +---- confidence medium --> Additional Retrieval --> (back to) Evidence Verification
      |
      +---- confidence low ------> Safe Fallback (never calls the LLM)
      |
    Explainability
      |
    END

Compiled once at import time (stateless graph definition — the request-
specific data all lives in the per-invocation `RAGState`, not on the
graph object), so `run_graph()` only pays the LLM/embedding/Qdrant cost
per call, not graph-construction overhead.
"""
from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.agents.authorization import authorization_context_node
from app.agents.explainability import explainability_node
from app.agents.modality_selection import modality_selection_node
from app.agents.query_understanding import query_understanding_node
from app.agents.response_generation import response_generation_node, safe_fallback_node
from app.agents.retrieval import adaptive_retrieval_node
from app.agents.state import RAGState
from app.agents.verification import evidence_verification_node

_MAX_RETRIEVAL_ATTEMPTS = 2


def _route_after_verification(state: RAGState) -> str:
    if state.get("retrieval_error"):
        return "safe_fallback"

    quality = state.get("evidence_quality", "low")
    attempts = state.get("retrieval_attempts", 1)

    if quality == "high":
        return "response_generation"
    if quality == "medium" and attempts < _MAX_RETRIEVAL_ATTEMPTS:
        return "additional_retrieval"
    if quality == "low":
        return "safe_fallback"
    # medium but already retried once — proceed rather than loop forever
    return "response_generation"


def build_graph():
    graph = StateGraph(RAGState)

    graph.add_node("query_understanding", query_understanding_node)
    graph.add_node("modality_selection", modality_selection_node)
    graph.add_node("authorization_context", authorization_context_node)
    graph.add_node("adaptive_retrieval", adaptive_retrieval_node)
    graph.add_node("evidence_verification", evidence_verification_node)
    graph.add_node("response_generation", response_generation_node)
    graph.add_node("safe_fallback", safe_fallback_node)
    graph.add_node("explainability", explainability_node)

    graph.set_entry_point("query_understanding")
    graph.add_edge("query_understanding", "modality_selection")
    graph.add_edge("modality_selection", "authorization_context")
    graph.add_edge("authorization_context", "adaptive_retrieval")
    graph.add_edge("adaptive_retrieval", "evidence_verification")

    graph.add_conditional_edges(
        "evidence_verification",
        _route_after_verification,
        {
            "response_generation": "response_generation",
            "additional_retrieval": "adaptive_retrieval",
            "safe_fallback": "safe_fallback",
        },
    )

    graph.add_edge("response_generation", "explainability")
    graph.add_edge("safe_fallback", "explainability")
    graph.add_edge("explainability", END)

    return graph.compile()


@lru_cache
def get_compiled_graph():
    return build_graph()
