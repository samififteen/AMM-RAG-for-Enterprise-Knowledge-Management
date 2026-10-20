import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_name: str
    file_type: str
    modality: str | None
    status: str
    # 0-100 ingestion progress + current stage label (null once the
    # pipeline has finished or never started). Always present so the
    # documents UI can render a determinate bar instead of a bare
    # "PROCESSING" pill that gives no sense of movement.
    processing_progress: int = 0
    processing_stage: str | None = None
    error_message: str | None
    processing_notes: str | None
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class DocumentChunkRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    content: str
    modality: str
    page_number: int | None
    section: str | None
    slide_number: int | None
    sheet_name: str | None
    cell_range: str | None
    has_embedding: bool
    embedding_model: str | None
    created_at: datetime

    @classmethod
    def from_chunk(cls, chunk) -> "DocumentChunkRead":
        # Deliberately built by hand rather than via from_attributes —
        # `has_embedding` is derived from the raw vector, which we never
        # want to serialize into the API response (noise for a chunk
        # listing UI; a client only needs to know it's searchable).
        return cls(
            id=chunk.id,
            document_id=chunk.document_id,
            content=chunk.content,
            modality=chunk.modality,
            page_number=chunk.page_number,
            section=chunk.section,
            slide_number=chunk.slide_number,
            sheet_name=chunk.sheet_name,
            cell_range=chunk.cell_range,
            has_embedding=chunk.embedding is not None,
            embedding_model=chunk.embedding_model,
            created_at=chunk.created_at,
        )
