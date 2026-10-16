"""
Personalization & Authorization Agent (spec section 6, Agent 5).

The actual enforcement — the part that matters — already lives in
`app.retrieval.vector_store` as a Qdrant query filter (Phase 6), applied
identically whether a query comes through this graph or the Phase 7
baseline. This node's job is narrower: make the authorization context
explicit as a distinct, inspectable step in the graph (matching spec
section 7's diagram, where "Authorization Context" is its own node
before retrieval) and record it in the trace, rather than leaving
"who's allowed to see what" as an implicit side effect buried inside
the retrieval call.
"""
import time

from app.agents.state import RAGState


def authorization_context_node(state: RAGState) -> dict:
    start = time.perf_counter()
    user = state["user"]
    latency_ms = int((time.perf_counter() - start) * 1000)

    return {
        "agent_trace": [{
            "agent": "authorization_context",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": f"role={user.role.name}, filter=owner-or-role (enforced at Qdrant query time)",
        }],
    }
