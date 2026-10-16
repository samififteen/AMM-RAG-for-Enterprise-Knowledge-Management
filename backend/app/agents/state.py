"""
Shared state for the LangGraph multi-agent pipeline (spec section 7).

`agent_trace` uses `Annotated[list, operator.add]` so each node appends
its own entry rather than overwriting the trace from the node before it
— this is what LangGraph checks to know a field should be merged by
concatenation instead of replacement.

`user` carries the live SQLAlchemy `User` ORM object (needed by the
retrieval agent for the authorization filter). This graph runs entirely
in-process per request with no checkpointing/persistence configured, so
state never needs to be JSON-serialized — safe to carry a live object
that a persisted graph could not.
"""
import operator
from typing import Annotated, TypedDict

from app.models.user import User


class RAGState(TypedDict, total=False):
    # --- input ---
    query: str
    user: User
    top_k: int

    # --- query understanding ---
    intent: str
    entities: list[str]
    required_modalities: list[str]
    requires_multi_modal: bool

    # --- modality selection ---
    retrieval_plan: dict

    # --- adaptive retrieval ---
    retrieved_results: list[dict]
    retrieval_strategy: str
    retrieval_attempts: int
    retrieval_error: str | None

    # --- evidence verification ---
    confidence_score: float
    evidence_quality: str
    verification_reason: str
    contradictions: list[str]
    retried: bool

    # --- response generation ---
    final_answer: str
    citations: list[dict]
    llm_name: str

    # --- explainability ---
    explanation: dict

    # --- observability (accumulates across every node) ---
    agent_trace: Annotated[list[dict], operator.add]
