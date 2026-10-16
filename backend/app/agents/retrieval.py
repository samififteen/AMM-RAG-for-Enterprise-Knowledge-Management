"""
Agent 3: Adaptive Retrieval (spec section 6).

Executes the retrieval plan Modality Selection produced. "Adaptive" here
has two real, testable meanings, not just a name: (1) the modality
filter itself changes what's searched based on query understanding, and
(2) this node is re-entered with a larger `top_k` when Evidence
Verification rates the first pass as only medium-confidence (see
app/agents/graph.py's conditional routing) — a genuine retry with a
different retrieval parameter, not a relabeled single pass.
"""
import time

from app.agents.state import RAGState
from app.retrieval.vector_store import VectorStoreError, get_vector_store
from app.services.embeddings.base import EmbeddingProviderError
from app.services.embeddings.factory import get_embedding_provider


def adaptive_retrieval_node(state: RAGState) -> dict:
    start = time.perf_counter()
    attempt = state.get("retrieval_attempts", 0) + 1
    # widen the search on a retry rather than just re-running the same
    # query with the same limit
    effective_top_k = state["top_k"] * 2 if attempt > 1 else state["top_k"]

    plan = state.get("retrieval_plan", {"modality_filter": None, "strategy": "dense_vector"})

    try:
        embedding_provider = get_embedding_provider()
        query_vector = embedding_provider.embed([state["query"]])[0]
        results = get_vector_store().search(
            query_vector,
            state["user"],
            limit=effective_top_k,
            modality_filter=plan.get("modality_filter"),
        )
        serialized = [
            {
                "chunk_id": r.payload["chunk_id"],
                "document_id": r.payload["document_id"],
                "file_name": r.payload["file_name"],
                "content": r.payload["content"],
                "score": r.score,
                "modality": r.payload.get("modality"),
                "page_number": r.payload.get("page_number"),
                "section": r.payload.get("section"),
                "slide_number": r.payload.get("slide_number"),
                "sheet_name": r.payload.get("sheet_name"),
                "cell_range": r.payload.get("cell_range"),
                "created_at": r.payload.get("created_at"),
            }
            for r in results
        ]
        status = "completed"
        error = None
    except (EmbeddingProviderError, VectorStoreError) as exc:
        serialized = []
        status = "failed"
        error = str(exc)

    latency_ms = int((time.perf_counter() - start) * 1000)
    trace_entry = {
        "agent": "adaptive_retrieval",
        "status": status,
        "latency_ms": latency_ms,
        "summary": (
            f"attempt={attempt}, top_k={effective_top_k}, strategy={plan.get('strategy')}, "
            f"found={len(serialized)}" if status == "completed" else f"error: {error}"
        ),
    }

    return {
        "retrieved_results": serialized,
        "retrieval_strategy": plan.get("strategy", "dense_vector"),
        "retrieval_attempts": attempt,
        "retrieval_error": error,
        "agent_trace": [trace_entry],
    }
