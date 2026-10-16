"""
Agent 6: Response Generation (spec section 6).

Only reached for medium/high confidence (see app/agents/graph.py's
routing) — low confidence goes to `safe_fallback_node` instead and never
calls the LLM at all. Spec section 4: "If evidence is weak, do NOT
confidently answer" — the honest way to guarantee that is to not ask a
generative model to try, not to prompt it to hedge and hope it listens.
"""
import time

from app.agents.state import RAGState
from app.services.llm.base import LLMProviderError
from app.services.llm.factory import get_llm_provider

_SYSTEM_PROMPT = (
    "You are an enterprise knowledge assistant. Answer the user's question "
    "using ONLY the provided context. If the context does not fully answer "
    "the question, say what's missing instead of guessing. Cite sources by "
    "their bracketed number, e.g. [1], where relevant."
)


def _build_prompt(query: str, results: list[dict], contradictions: list[str] | None = None) -> str:
    if not results:
        context_block = "(no relevant documents were found)"
    else:
        blocks = []
        for i, r in enumerate(results):
            location = (
                (r.get("page_number") and f"Page {r['page_number']}")
                or (r.get("slide_number") and f"Slide {r['slide_number']}")
                or (r.get("sheet_name") and f"Sheet: {r['sheet_name']}")
                or r.get("section")
            )
            header = f"[{i + 1}] {r['file_name']}" + (f" — {location}" if location else "")
            blocks.append(f"{header}\n{r['content']}")
        context_block = "\n\n".join(blocks)

    contradiction_block = ""
    if contradictions:
        contradiction_lines = "\n".join(f"- {c}" for c in contradictions)
        contradiction_block = (
            f"\n\nCONTRADICTIONS DETECTED:\n{contradiction_lines}\n"
            "You MUST explicitly mention this conflict in your answer — state both "
            "values and which sources they come from — rather than silently picking one."
        )

    return f"Context:\n{context_block}{contradiction_block}\n\nQuestion: {query}\n\nAnswer:"


def response_generation_node(state: RAGState) -> dict:
    start = time.perf_counter()
    results = state.get("retrieved_results", [])
    contradictions = state.get("contradictions", [])
    prompt = _build_prompt(state["query"], results, contradictions)

    try:
        llm = get_llm_provider()
        answer_text = llm.generate(prompt, system=_SYSTEM_PROMPT)
        status = "completed"
    except LLMProviderError as exc:
        llm = None
        answer_text = f"Answer generation is currently unavailable: {exc}"
        status = "failed"

    citations = [
        {
            "number": i + 1,
            "chunk_id": r["chunk_id"],
            "document_id": r["document_id"],
            "file_name": r["file_name"],
            "score": r["score"],
            "page_number": r.get("page_number"),
            "section": r.get("section"),
            "slide_number": r.get("slide_number"),
            "sheet_name": r.get("sheet_name"),
            "cell_range": r.get("cell_range"),
        }
        for i, r in enumerate(results)
    ]

    latency_ms = int((time.perf_counter() - start) * 1000)
    return {
        "final_answer": answer_text,
        "citations": citations,
        "llm_name": llm.name() if llm is not None else "none (provider unavailable)",
        "agent_trace": [{
            "agent": "response_generation",
            "status": status,
            "latency_ms": latency_ms,
            "summary": f"generated {len(answer_text)} chars from {len(results)} source(s)"
            + (f", flagged {len(contradictions)} contradiction(s)" if contradictions else ""),
        }],
    }


def safe_fallback_node(state: RAGState) -> dict:
    """
    Two distinct reasons land here, and they must never be conflated in
    the message: (1) spec sections 4/20 — a low-confidence query gets an
    honest "insufficient evidence" response instead of a hallucinated
    guess, and (2) retrieval itself failed (Qdrant/embedding unreachable)
    — an infrastructure problem, not a finding about the knowledge base,
    and saying so plainly matters: telling a user "no evidence exists"
    when the real issue is "the search backend is down" would be its own
    small dishonesty. Neither path calls the LLM — but a query that hit
    low confidence *because* of a detected contradiction (spec section 9)
    still deserves to be told about the conflict, not just "insufficient
    evidence" with no explanation of why.
    """
    start = time.perf_counter()
    retrieval_error = state.get("retrieval_error")
    contradictions = state.get("contradictions", [])

    if retrieval_error:
        message = f"Search is temporarily unavailable: {retrieval_error}"
        summary = "retrieval infrastructure failed — returned an honest error, not a fabricated answer"
    elif contradictions:
        contradiction_lines = "\n".join(f"- {c}" for c in contradictions)
        message = (
            "Confidence is too low to answer definitively, in part because the "
            f"available sources conflict:\n{contradiction_lines}\n"
            "Please review these sources directly, or confirm which one is current."
        )
        summary = "contradiction(s) detected and low confidence — disclosed the conflict instead of guessing"
    else:
        message = (
            "Insufficient evidence was found in the organization's knowledge "
            "base to answer this confidently. Try rephrasing the question, "
            "or confirm the relevant document has been uploaded and processed."
        )
        summary = "confidence too low — returned an honest non-answer instead of generating one"

    latency_ms = int((time.perf_counter() - start) * 1000)
    return {
        "final_answer": message,
        "citations": [],
        "llm_name": "none (safe fallback — LLM not called)",
        "agent_trace": [{
            "agent": "safe_fallback",
            "status": "completed",
            "latency_ms": latency_ms,
            "summary": summary,
        }],
    }
