"""Chat schema. Business logic lands in Phase 7 (baseline RAG) —
app/services/rag/baseline.py and app/api/chat.py."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)

    # Ordering key for the same reason DocumentChunk has one (Phase 6):
    # Postgres's now() is the transaction start time, not per-statement,
    # so rows committed together can't be reliably ordered by created_at.
    sequence_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Citations: list of {chunk_id, document_id, file_name, page_number,
    # section, slide_number, sheet_name, cell_range, score} — populated
    # only on assistant messages produced by a RAG pipeline.
    citations: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)

    # Which pipeline produced this message — "baseline" (Phase 7) vs.
    # a later "amm_rag" (Phase 8+) — this is exactly what spec section 21
    # (baseline vs. proposed comparison) needs to distinguish runs by.
    pipeline: Mapped[str | None] = mapped_column(String(50), nullable=True)

    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")
