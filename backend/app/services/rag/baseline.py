"""
Basic RAG baseline (spec section 21):

    Query -> Vector Retrieval -> LLM -> Answer

Deliberately the "dumb" pipeline — no query understanding, no adaptive
modality selection, no evidence verification, no confidence scoring, no
explainability layer. Phase 8+ builds the adaptive multi-agent system
(AMM-RAG) on the same retrieval/embedding/LLM building blocks; Phase 21's
evaluation compares the two using `QueryLog.pipeline` / `Message.pipeline`
= "baseline" vs a later "amm_rag".

Authorization is not part of what a "simpler" pipeline gets to skip —
the same RBAC-filtered retrieval from Phase 6 applies here exactly as it
does everywhere else.
"""
import time
from dataclasses import dataclass

from app.models.user import User
from app.retrieval.vector_store import VectorStoreError, get_vector_store
from app.services.embeddings.base import EmbeddingProviderError
from app.services.embeddings.factory import get_embedding_provider
from app.services.llm.base import LLMProviderError
from app.services.llm.factory import get_llm_provider

PIPELINE_NAME = "baseline"

_SYSTEM_PROMPT = (
    "You are an enterprise knowledge assistant. Answer the user's question "
    "using ONLY the provided context. If the context does not contain "
    "enough information to answer, say so plainly instead of guessing. "
    "Cite sources by their bracketed number, e.g. [1], where relevant."
)


class RagPipelineError(Exception):
    """Raised when any stage of the baseline pipeline (embedding,
    retrieval, or generation) fails — callers surface this as a 503,
    not a 500, since it reflects an unavailable dependency, not a bug."""


@dataclass
class Citation:
    number: int
    chunk_id: str
    document_id: str
    file_name: str
    score: float
    page_number: int | None = None
    section: str | None = None
    slide_number: int | None = None
    sheet_name: str | None = None
    cell_range: str | None = None

    def location_label(self) -> str | None:
        if self.page_number is not None:
            return f"Page {self.page_number}"
        if self.slide_number is not None:
            return f"Slide {self.slide_number}"
        if self.sheet_name is not None:
            return f"Sheet: {self.sheet_name}" + (f" — {self.cell_range}" if self.cell_range else "")
        return self.section

    def to_dict(self) -> dict:
        return {
            "number": self.number,
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "file_name": self.file_name,
            "score": self.score,
            "page_number": self.page_number,
            "section": self.section,
            "slide_number": self.slide_number,
            "sheet_name": self.sheet_name,
            "cell_range": self.cell_range,
        }


@dataclass
class BaselineAnswer:
    answer: str
    citations: list[Citation]
    latency_ms: int
    llm_name: str
    had_context: bool


def _build_prompt(query: str, citations: list[Citation], contents: list[str]) -> str:
    if not citations:
        context_block = "(no relevant documents were found)"
    else:
        blocks = []
        for citation, content in zip(citations, contents):
            location = citation.location_label()
            header = f"[{citation.number}] {citation.file_name}" + (f" — {location}" if location else "")
            blocks.append(f"{header}\n{content}")
        context_block = "\n\n".join(blocks)
    return f"Context:\n{context_block}\n\nQuestion: {query}\n\nAnswer:"


def answer_query(query: str, user: User, top_k: int = 5) -> BaselineAnswer:
    start = time.perf_counter()

    try:
        embedding_provider = get_embedding_provider()
        query_vector = embedding_provider.embed([query])[0]
    except EmbeddingProviderError as exc:
        raise RagPipelineError(f"Could not embed the query: {exc}") from exc

    try:
        results = get_vector_store().search(query_vector, user, limit=top_k)
    except VectorStoreError as exc:
        raise RagPipelineError(f"Retrieval is unavailable: {exc}") from exc

    citations = [
        Citation(
            number=i + 1,
            chunk_id=r.payload["chunk_id"],
            document_id=r.payload["document_id"],
            file_name=r.payload["file_name"],
            score=r.score,
            page_number=r.payload.get("page_number"),
            section=r.payload.get("section"),
            slide_number=r.payload.get("slide_number"),
            sheet_name=r.payload.get("sheet_name"),
            cell_range=r.payload.get("cell_range"),
        )
        for i, r in enumerate(results)
    ]
    contents = [r.payload["content"] for r in results]
    prompt = _build_prompt(query, citations, contents)

    try:
        llm = get_llm_provider()
        answer_text = llm.generate(prompt, system=_SYSTEM_PROMPT)
    except LLMProviderError as exc:
        raise RagPipelineError(f"Answer generation failed: {exc}") from exc

    latency_ms = int((time.perf_counter() - start) * 1000)
    return BaselineAnswer(
        answer=answer_text,
        citations=citations,
        latency_ms=latency_ms,
        llm_name=llm.name(),
        had_context=bool(citations),
    )
