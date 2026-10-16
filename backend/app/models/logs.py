"""
Traceability schema (spec section 19: every query should be traceable).

Populated starting Phase 7 (baseline RAG) for query_text/final_answer/
status/latency_ms/pipeline; intent/required_modalities stay null until
the Query Understanding Agent exists (Phase 8) — RetrievalLog,
VerificationResult, and AgentExecution likewise wait for their phases.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class QueryLog(Base):
    __tablename__ = "query_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    required_modalities: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)

    # "baseline" (Phase 7) vs. a later "amm_rag" (Phase 8+) — spec
    # section 21's baseline-vs-proposed comparison needs runs tagged by
    # which pipeline produced them.
    pipeline: Mapped[str | None] = mapped_column(String(50), nullable=True)

    final_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    retrieval_logs: Mapped[list["RetrievalLog"]] = relationship(back_populates="query_log", cascade="all, delete-orphan")
    verification_result: Mapped["VerificationResult"] = relationship(back_populates="query_log", uselist=False, cascade="all, delete-orphan")
    agent_executions: Mapped[list["AgentExecution"]] = relationship(back_populates="query_log", cascade="all, delete-orphan")


class RetrievalLog(Base):
    __tablename__ = "retrieval_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_log_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("query_logs.id", ondelete="CASCADE"), nullable=False)

    strategy: Mapped[str] = mapped_column(String(50), nullable=False)
    modality: Mapped[str] = mapped_column(String(30), nullable=False)
    retrieved_chunk_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    similarity_scores: Mapped[list[float] | None] = mapped_column(ARRAY(Float), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    query_log: Mapped["QueryLog"] = relationship(back_populates="retrieval_logs")


class VerificationResult(Base):
    __tablename__ = "verification_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_log_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("query_logs.id", ondelete="CASCADE"), nullable=False, unique=True)

    evidence_quality: Mapped[str | None] = mapped_column(String(20), nullable=True)
    contradictions: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    supporting_source_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    verification_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    query_log: Mapped["QueryLog"] = relationship(back_populates="verification_result")


class AgentExecution(Base):
    """One row per agent node executed for a given query (LangGraph run)."""
    __tablename__ = "agent_executions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_log_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("query_logs.id", ondelete="CASCADE"), nullable=False)

    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # completed | skipped | failed
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    query_log: Mapped["QueryLog"] = relationship(back_populates="agent_executions")
