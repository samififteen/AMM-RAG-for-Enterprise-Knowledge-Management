"""
Agent 2: Modality Selection (spec section 6).

Maps the query-level modality categories from Query Understanding onto
the actual `modality` values stored on chunks (see
app/ingestion/extractors/), since a few query-level categories overlap
with more than one stored modality (a "chart" isn't its own extracted
modality yet — the closest real matches are table/spreadsheet/image
content).

When the only detected modality is the generic default ("text"), no
modality filter is applied at all — over-constraining a query that
wasn't confidently classified would risk excluding relevant content,
which is worse than not filtering.
"""
import time

from app.agents.state import RAGState

_MODALITY_MAP = {
    "text": ["text", "scanned_document", "presentation"],
    "table": ["table", "spreadsheet"],
    "spreadsheet": ["spreadsheet", "table"],
    "chart": ["table", "spreadsheet", "image"],
    "presentation": ["presentation"],
    "image": ["image", "scanned_document"],
}


def modality_selection_node(state: RAGState) -> dict:
    start = time.perf_counter()
    required = state.get("required_modalities", ["text"])

    if required == ["text"]:
        plan = {"modality_filter": None, "strategy": "dense_vector"}
    else:
        mapped: set[str] = set()
        for modality in required:
            mapped.update(_MODALITY_MAP.get(modality, [modality]))
        plan = {"modality_filter": sorted(mapped), "strategy": "dense_vector_modality_filtered"}

    latency_ms = int((time.perf_counter() - start) * 1000)
    return {
        "retrieval_plan": plan,
        "agent_trace": [{
            "agent": "modality_selection",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": f"strategy={plan['strategy']}, filter={plan['modality_filter']}",
        }],
    }
