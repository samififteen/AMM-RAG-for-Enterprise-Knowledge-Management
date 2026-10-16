"""
Qdrant vector store integration.

Every point's payload carries the same access-control fields the spec's
example metadata block calls for (section 4): document_id, chunk_id,
file_name, page/slide/sheet references, modality, owner_id, and
allowed_roles. Authorization is enforced as a Qdrant `Filter` passed
into the search call itself — never a Python-side filter applied to
results Qdrant already returned. That distinction is the whole point of
spec section 3's instruction: a query filter means an unauthorized point
is never ranked, returned, or even seen by application code; a
post-filter would mean an authorized-but-lower-ranked result could be
silently pushed out of the top-k by an unauthorized one that scored
higher, or leak into ranking/telemetry before being dropped.

The visibility rule mirrors app/services/document_service.py exactly —
ADMIN/MANAGER see everything, everyone else sees their own documents
plus anything a document's `allowed_roles` explicitly grants their role
(via DocumentPermission, wired up in Phase 12). Keeping this one rule
consistent across the relational listing and the vector search is
deliberate: two authorization implementations that could drift apart is
worse than one that's reused.
"""
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.http.exceptions import UnexpectedResponse

from app.core.config import get_settings
from app.models.document import Document, DocumentChunk
from app.models.user import User

settings = get_settings()

_ELEVATED_ROLES = {"ADMIN", "MANAGER"}


class VectorStoreError(Exception):
    """Raised when Qdrant is unreachable or a call otherwise fails —
    callers decide whether that's fatal or a gracefully-degraded note."""


class QdrantVectorStore:
    def __init__(self):
        self._client: QdrantClient | None = None

    def _get_client(self) -> QdrantClient:
        if self._client is None:
            try:
                self._client = QdrantClient(
                    url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY
                )
            except Exception as exc:  # noqa: BLE001
                raise VectorStoreError(f"Could not connect to Qdrant: {exc}") from exc
        return self._client

    def ensure_collection(self, vector_size: int) -> None:
        client = self._get_client()
        try:
            client.get_collection(settings.QDRANT_COLLECTION)
        except (UnexpectedResponse, ValueError):
            try:
                client.create_collection(
                    collection_name=settings.QDRANT_COLLECTION,
                    vectors_config=qmodels.VectorParams(
                        size=vector_size, distance=qmodels.Distance.COSINE
                    ),
                )
                # Payload indexes aren't required for filtering correctness
                # (Qdrant can filter unindexed fields), only for speed —
                # created up front since access-control filtering is on
                # the hot path of every search.
                client.create_payload_index(
                    settings.QDRANT_COLLECTION, "owner_id", qmodels.PayloadSchemaType.KEYWORD
                )
                client.create_payload_index(
                    settings.QDRANT_COLLECTION, "allowed_roles", qmodels.PayloadSchemaType.KEYWORD
                )
                client.create_payload_index(
                    settings.QDRANT_COLLECTION, "document_id", qmodels.PayloadSchemaType.KEYWORD
                )
            except Exception as exc:  # noqa: BLE001
                raise VectorStoreError(f"Could not create Qdrant collection: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"Could not reach Qdrant: {exc}") from exc

    def upsert_chunks(self, chunks: list[DocumentChunk], document: Document) -> None:
        """Upserts every chunk that has an embedding. Chunks without one
        (embedding generation failed — see extraction_service.py) are
        skipped, not upserted with a placeholder vector."""
        embeddable = [c for c in chunks if c.embedding is not None]
        if not embeddable:
            return

        client = self._get_client()
        points = [
            qmodels.PointStruct(
                id=str(chunk.id),
                vector=chunk.embedding,
                payload={
                    "document_id": str(document.id),
                    "chunk_id": str(chunk.id),
                    "file_name": document.file_name,
                    "page_number": chunk.page_number,
                    "section": chunk.section,
                    "slide_number": chunk.slide_number,
                    "sheet_name": chunk.sheet_name,
                    "cell_range": chunk.cell_range,
                    "modality": chunk.modality,
                    "content": chunk.content,
                    "created_at": chunk.created_at.isoformat() if chunk.created_at else None,
                    "owner_id": str(document.owner_id),
                    "allowed_roles": chunk.allowed_roles or [],
                },
            )
            for chunk in embeddable
        ]
        try:
            client.upsert(collection_name=settings.QDRANT_COLLECTION, points=points)
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"Could not upsert points into Qdrant: {exc}") from exc

    def delete_by_document(self, document_id) -> None:
        client = self._get_client()
        try:
            client.delete(
                collection_name=settings.QDRANT_COLLECTION,
                points_selector=qmodels.FilterSelector(
                    filter=qmodels.Filter(
                        must=[
                            qmodels.FieldCondition(
                                key="document_id", match=qmodels.MatchValue(value=str(document_id))
                            )
                        ]
                    )
                ),
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"Could not delete Qdrant points for document {document_id}: {exc}") from exc

    def update_allowed_roles(self, point_ids: list[str], allowed_roles: list[str]) -> None:
        """
        A payload-only update (no re-embedding, no vector change) — used
        when a DocumentPermission grant changes, so the new visibility
        takes effect on the next search immediately rather than needing
        a full reindex.
        """
        client = self._get_client()
        try:
            client.set_payload(
                collection_name=settings.QDRANT_COLLECTION,
                payload={"allowed_roles": allowed_roles},
                points=point_ids,
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"Could not update allowed_roles in Qdrant: {exc}") from exc

    def _authorization_filter(self, user: User) -> qmodels.Filter | None:
        if user.role.name in _ELEVATED_ROLES:
            return None  # no filter — visible to everything, same rule as document_service
        return qmodels.Filter(
            should=[
                qmodels.FieldCondition(key="owner_id", match=qmodels.MatchValue(value=str(user.id))),
                qmodels.FieldCondition(
                    key="allowed_roles", match=qmodels.MatchAny(any=[user.role.name])
                ),
            ]
        )

    def search(
        self,
        query_vector: list[float],
        user: User,
        limit: int = 5,
        modality_filter: list[str] | None = None,
    ) -> list[qmodels.ScoredPoint]:
        client = self._get_client()
        must_conditions: list = []
        if modality_filter:
            must_conditions.append(
                qmodels.FieldCondition(key="modality", match=qmodels.MatchAny(any=modality_filter))
            )
        auth_filter = self._authorization_filter(user)
        if auth_filter is not None:
            must_conditions.append(auth_filter)
        combined_filter = qmodels.Filter(must=must_conditions) if must_conditions else None

        try:
            return client.search(
                collection_name=settings.QDRANT_COLLECTION,
                query_vector=query_vector,
                query_filter=combined_filter,
                limit=limit,
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(f"Qdrant search failed: {exc}") from exc


@lru_cache
def get_vector_store() -> QdrantVectorStore:
    return QdrantVectorStore()
