import uuid

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResultRead(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    file_name: str
    content: str
    score: float
    modality: str
    page_number: int | None
    section: str | None
    slide_number: int | None
    sheet_name: str | None
    cell_range: str | None
