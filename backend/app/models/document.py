"""
Document and chunk schema.

Extraction (Phase 4) and chunking+embeddings (Phase 5) write to
DocumentChunk directly; Qdrant integration (Phase 6) is what will make
`qdrant_point_id` meaningful.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import DocumentStatus, Modality


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    modality: Mapped[str] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=DocumentStatus.UPLOADED.value, nullable=False)
    # Ingestion progress for the UI: a 0-100 percentage plus a
    # human-readable stage ("Extracting text", "Generating embeddings",
    # …) written by app/services/extraction_service.py as the background
    # pipeline moves through its phases. Without these, a document sits
    # at status=PROCESSING for the whole run and the user can't tell
    # "still working" from "stuck".
    processing_progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_stage: Mapped[str | None] = mapped_column(String(60), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    owner: Mapped["User"] = relationship()

    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    permissions: Mapped[list["DocumentPermission"]] = relationship(back_populates="document", cascade="all, delete-orphan")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class DocumentPermission(Base):
    """Which roles may access a given document (server-side enforced RBAC)."""
    __tablename__ = "document_permissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)

    document: Mapped["Document"] = relationship(back_populates="permissions")
    role: Mapped["Role"] = relationship()


class DocumentChunk(Base):
    """
    A single retrievable unit of a document. The embedding vector itself
    lives in Qdrant (Phase 6) — this row is the Postgres-side provenance
    record so citations (page/section/sheet) survive independent of the
    vector store.
    """
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)

    # Chunks created in the same processing run share the same
    # `created_at` (Postgres's now() is the transaction start time, not
    # per-statement) — this is the real, explicit ordering key for
    # reconstructing extraction/chunking order, not a timestamp.
    sequence_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    content: Mapped[str] = mapped_column(Text, nullable=False)
    modality: Mapped[str] = mapped_column(String(30), nullable=False)

    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section: Mapped[str | None] = mapped_column(String(255), nullable=True)
    slide_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sheet_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cell_range: Mapped[str | None] = mapped_column(String(50), nullable=True)

    qdrant_point_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    allowed_roles: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)

    # Staging area for Phase 5 (chunking + embeddings) ahead of Phase 6
    # (Qdrant integration) — once Qdrant is wired up, it becomes the
    # source of truth for vector search and these columns become a
    # debug/audit trail rather than the primary storage.
    embedding: Mapped[list[float] | None] = mapped_column(ARRAY(Float), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    document: Mapped["Document"] = relationship(back_populates="chunks")
