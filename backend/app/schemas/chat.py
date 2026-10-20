import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    conversation_id: uuid.UUID | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    # "amm_rag" (default) is the proposed adaptive multi-agent pipeline
    # (Phase 8-10, 13); "baseline" is the deliberately simple Phase 7
    # pipeline, kept selectable so spec section 21's baseline-vs-proposed
    # comparison has both to compare.
    pipeline: Literal["amm_rag", "baseline"] = "amm_rag"


class CitationRead(BaseModel):
    number: int
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    file_name: str
    score: float
    page_number: int | None = None
    section: str | None = None
    slide_number: int | None = None
    sheet_name: str | None = None
    cell_range: str | None = None


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    content: str
    citations: list[CitationRead] | None
    pipeline: str | None
    confidence_score: float | None
    created_at: datetime


class ExplanationRead(BaseModel):
    """"Why this answer?" panel data — populated only for the amm_rag
    pipeline, which is the one that actually verifies evidence."""
    confidence_score: float
    evidence_quality: str
    verification_reason: str
    retrieval_strategy: str
    retrieval_attempts: int
    modalities_searched: list[str]
    num_supporting_sources: int
    distinct_documents: int
    contradictions: list[str]
    intent: str | None


class MessageExplanationRead(BaseModel):
    """LLM-written explanation of a stored answer — what the chat
    "Explain" button produces, distinct from ExplanationRead (the
    deterministic pipeline telemetry in the side panel)."""

    message_id: uuid.UUID
    explanation: str
    # Provider identifier, e.g. "ollama:llama3.1" — None when no real
    # model was reachable and the deterministic fallback ran instead.
    model: str | None
    fallback: bool


class AgentTraceStepRead(BaseModel):
    agent: str
    status: str
    latency_ms: int
    summary: str


class ChatQueryResponse(BaseModel):
    conversation_id: uuid.UUID
    message: MessageRead
    latency_ms: int
    pipeline: str
    explanation: ExplanationRead | None = None
    agent_trace: list[AgentTraceStepRead] | None = None


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str | None
    created_at: datetime


class ConversationDetailRead(ConversationRead):
    messages: list[MessageRead]
