"""
Agent 1: Query Understanding (spec section 6).

Deliberately rule-based rather than an LLM call. This is a genuine
architecture choice, not just a workaround for this sandbox's unreliable
LLM access: routing/classification ahead of an expensive generation call
is a well-established real-world pattern (keeps latency and cost down,
and works identically no matter which LLM_PROVIDER is configured or
reachable — the one thing every part of this pipeline shouldn't have to
depend on an LLM for is deciding whether to *call* one). Swapping this
for an LLM-based classifier later is a contained change — the agent's
output contract (intent/entities/required_modalities) doesn't change.
"""
import time

from app.agents.state import RAGState

_MODALITY_KEYWORDS = {
    "spreadsheet": ["revenue", "spreadsheet", "excel", "sales figures", "budget", "quarter", "q1", "q2", "q3", "q4", "financial"],
    "chart": ["chart", "graph", "trend", "trends"],
    "table": ["table"],
    "presentation": ["slide", "presentation", "deck", "powerpoint"],
    "image": ["image", "picture", "photo", "scan", "scanned", "diagram"],
}

_INTENT_KEYWORDS = {
    "policy_lookup": ["policy", "leave", "handbook", "entitlement", "benefits", "hr "],
    "financial_analysis": ["revenue", "profit", "financial", "budget", "sales", "earnings"],
    "document_lookup": ["which document", "where is", "find the document", "what document"],
    "security_lookup": ["security", "password", "authentication", "access control", "mfa"],
}

_STOPWORDS = {
    "what", "when", "where", "which", "does", "the", "and", "for", "with",
    "about", "have", "that", "this", "from", "your", "will", "would",
}


def _classify(query: str) -> dict:
    q = query.lower()

    required_modalities: set[str] = set()
    for modality, keywords in _MODALITY_KEYWORDS.items():
        if any(k in q for k in keywords):
            required_modalities.add(modality)
    if not required_modalities:
        required_modalities.add("text")

    intent = "general_question"
    for candidate_intent, keywords in _INTENT_KEYWORDS.items():
        if any(k in q for k in keywords):
            intent = candidate_intent
            break

    entities = [
        w.strip("?.,!\"'") for w in query.split()
        if len(w) > 4 and w.strip("?.,!\"'").lower() not in _STOPWORDS
    ][:5]

    return {
        "intent": intent,
        "entities": entities,
        "required_modalities": sorted(required_modalities),
        "requires_multi_modal": len(required_modalities) > 1,
    }


def query_understanding_node(state: RAGState) -> dict:
    start = time.perf_counter()
    analysis = _classify(state["query"])
    latency_ms = int((time.perf_counter() - start) * 1000)

    return {
        "intent": analysis["intent"],
        "entities": analysis["entities"],
        "required_modalities": analysis["required_modalities"],
        "requires_multi_modal": analysis["requires_multi_modal"],
        "agent_trace": [{
            "agent": "query_understanding",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": f"intent={analysis['intent']}, modalities={analysis['required_modalities']}",
        }],
    }
