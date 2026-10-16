"""
POST /api/search

Deliberately minimal: embeds the query, searches Qdrant with the same
owner-or-role authorization filter used everywhere else, and returns raw
chunks with similarity scores. This is Phase 6's "prove retrieval
actually works" endpoint, not the chat/answer feature — there is no LLM
call, no evidence verification, no confidence score, and no answer
generation here. Those are Phase 7 (basic RAG baseline) and beyond.
"""
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.user import User
from app.retrieval.vector_store import VectorStoreError, get_vector_store
from app.schemas.search import SearchRequest, SearchResultRead
from app.services.embeddings.base import EmbeddingProviderError
from app.services.embeddings.factory import get_embedding_provider

router = APIRouter()


@router.post("", response_model=list[SearchResultRead])
def search_chunks(
    payload: SearchRequest,
    current_user: User = Depends(get_current_user),
) -> list[SearchResultRead]:
    try:
        provider = get_embedding_provider()
        query_vector = provider.embed([payload.query])[0]
    except EmbeddingProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Search is temporarily unavailable: {exc}",
        )

    try:
        results = get_vector_store().search(query_vector, current_user, limit=payload.top_k)
    except VectorStoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Search is temporarily unavailable: {exc}",
        )

    return [
        SearchResultRead(
            chunk_id=r.payload["chunk_id"],
            document_id=r.payload["document_id"],
            file_name=r.payload["file_name"],
            content=r.payload["content"],
            score=r.score,
            modality=r.payload["modality"],
            page_number=r.payload.get("page_number"),
            section=r.payload.get("section"),
            slide_number=r.payload.get("slide_number"),
            sheet_name=r.payload.get("sheet_name"),
            cell_range=r.payload.get("cell_range"),
        )
        for r in results
    ]
