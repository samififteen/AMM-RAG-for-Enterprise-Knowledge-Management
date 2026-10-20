"""
Extraction + chunking + embedding + Qdrant upsert orchestration.

Runs as a FastAPI BackgroundTask (spec section 17 explicitly allows this
as the interim step before Celery in Phase 17: "FastAPI background tasks
for the initial implementation if Celery creates unnecessary complexity").
Opens its own DB session rather than reusing the request's — a background
task must not depend on a request-scoped session that may already be
closed, and this is also the pattern a future Celery worker will use
anyway.
"""
import logging
import uuid
from dataclasses import dataclass

from sqlalchemy import select

from app.core.config import get_settings
from app.database import session as db_session_module
from app.ingestion.chunking import split_into_chunks
from app.ingestion.extractors.base import ExtractedUnit, ExtractionError
from app.ingestion.pipeline import extract_document
from app.models.document import Document, DocumentChunk
from app.models.enums import DocumentStatus
from app.retrieval.vector_store import VectorStoreError, get_vector_store
from app.services.embeddings.base import EmbeddingProviderError
from app.services.embeddings.factory import get_embedding_provider

logger = logging.getLogger("amm_rag.extraction")
settings = get_settings()


@dataclass
class _PendingChunk:
    unit: ExtractedUnit
    content: str
    section: str | None


_STAGES = {
    "preparing": (5, "Preparing"),
    "clearing": (12, "Clearing previous index"),
    "extracting": (20, "Extracting text"),
    "chunking": (45, "Splitting into chunks"),
    "embedding": (60, "Generating embeddings"),
    "indexing": (85, "Indexing vectors"),
    "finalizing": (95, "Finalizing"),
    "completed": (100, "Completed"),
}


def _set_stage(db, document: Document, stage: str) -> None:
    """Publishes (percent, label) for the documents UI. Committed
    immediately so the polling frontend sees each phase transition as it
    happens — the whole point is that the user never stares at a static
    "PROCESSING" pill wondering whether ingestion is alive.

    Progress only ever moves forward within one run (the guard), so a
    poll can never show the bar jumping backwards; the reset for a
    reindex happens in the route before the task starts.
    """
    progress, label = _STAGES[stage]
    if progress > (document.processing_progress or 0):
        document.processing_progress = progress
    document.processing_stage = label
    db.commit()


def _build_pending_chunks(units: list[ExtractedUnit]) -> list[_PendingChunk]:
    """Applies Phase 5 size-bounded splitting on top of each Phase 4
    structural unit, relabeling `section` with a part indicator when a
    unit had to be split."""
    pending: list[_PendingChunk] = []
    for unit in units:
        pieces = split_into_chunks(
            unit.content, unit.modality, settings.CHUNK_MAX_CHARS, settings.CHUNK_OVERLAP_CHARS
        )
        total = len(pieces)
        for i, piece in enumerate(pieces):
            if total > 1:
                section = f"{unit.section} (part {i + 1}/{total})" if unit.section else f"Part {i + 1}/{total}"
            else:
                section = unit.section
            pending.append(_PendingChunk(unit=unit, content=piece, section=section))
    return pending


def process_document_background(document_id: uuid.UUID) -> None:
    db = db_session_module.SessionLocal()
    try:
        document = db.get(Document, document_id)
        if document is None:
            logger.warning("process_document_background: document %s not found", document_id)
            return

        document.status = DocumentStatus.PROCESSING.value
        document.error_message = None
        document.processing_notes = None
        document.processing_progress = 0
        document.processing_stage = None
        db.commit()
        _set_stage(db, document, "preparing")

        # Idempotent: if this document was already processed before (a
        # reindex, not a first-time upload), clear out its previous
        # chunks and vectors first rather than accumulating duplicates.
        existing_chunks = db.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == document.id)
        ).all()
        if existing_chunks:
            _set_stage(db, document, "clearing")
            try:
                get_vector_store().delete_by_document(document.id)
            except VectorStoreError as exc:
                logger.warning(
                    "Could not clear old Qdrant points for document %s before reindex: %s",
                    document_id, exc,
                )
            for chunk in existing_chunks:
                db.delete(chunk)
            db.commit()

        _set_stage(db, document, "extracting")
        try:
            result = extract_document(document.storage_path, document.file_type)
        except ExtractionError as exc:
            document.status = DocumentStatus.FAILED.value
            document.error_message = str(exc)
            db.commit()
            logger.info("Extraction failed for document %s: %s", document_id, exc)
            return
        except Exception as exc:  # noqa: BLE001 — never let an unexpected
            # extractor bug crash the background task silently; record it.
            document.status = DocumentStatus.FAILED.value
            document.error_message = f"Unexpected extraction error: {exc}"
            db.commit()
            logger.exception("Unexpected extraction error for document %s", document_id)
            return

        _set_stage(db, document, "chunking")
        pending_chunks = _build_pending_chunks(result.units)

        # Embed in one batched call per document rather than per chunk —
        # meaningfully faster for the real sentence-transformers provider,
        # and a good habit regardless of which provider is configured.
        embeddings: list[list[float]] | None = None
        embedding_model_name: str | None = None
        embedding_warning: str | None = None
        if pending_chunks:
            _set_stage(db, document, "embedding")
            try:
                provider = get_embedding_provider()
                embeddings = provider.embed([c.content for c in pending_chunks])
                embedding_model_name = provider.name()
            except EmbeddingProviderError as exc:
                # Extraction still succeeded — a chunk without an
                # embedding is still viewable and still has correct
                # provenance; it just isn't semantically searchable until
                # embeddings can be (re)generated. Documented, not faked.
                embedding_warning = f"Embeddings could not be generated: {exc}"
                logger.warning("Embedding failed for document %s: %s", document_id, exc)

        chunk_rows: list[DocumentChunk] = []
        for i, pending in enumerate(pending_chunks):
            chunk = DocumentChunk(
                document_id=document.id,
                sequence_index=i,
                content=pending.content,
                modality=pending.unit.modality,
                page_number=pending.unit.page_number,
                section=pending.section,
                slide_number=pending.unit.slide_number,
                sheet_name=pending.unit.sheet_name,
                cell_range=pending.unit.cell_range,
                embedding=embeddings[i] if embeddings else None,
                embedding_model=embedding_model_name,
            )
            db.add(chunk)
            chunk_rows.append(chunk)

        # Flush (not commit) to populate IDs and server-side timestamps
        # without ending the transaction — the Qdrant payload and
        # qdrant_point_id both need the real chunk.id.
        db.flush()

        qdrant_warning: str | None = None
        if any(c.embedding is not None for c in chunk_rows):
            _set_stage(db, document, "indexing")
            try:
                vector_store = get_vector_store()
                vector_store.ensure_collection(settings.EMBEDDING_DIMENSION)
                vector_store.upsert_chunks(chunk_rows, document)
                for chunk in chunk_rows:
                    if chunk.embedding is not None:
                        chunk.qdrant_point_id = str(chunk.id)
            except VectorStoreError as exc:
                # Chunks and their embeddings are still safely in Postgres
                # — they just aren't searchable via Qdrant yet. Documented
                # degradation, same pattern as the embedding failure above,
                # not a reason to fail the whole document.
                qdrant_warning = f"Chunks embedded but could not be synced to Qdrant: {exc}"
                logger.warning("Qdrant upsert failed for document %s: %s", document_id, exc)

        _set_stage(db, document, "finalizing")
        document.modality = result.document_modality
        document.status = DocumentStatus.COMPLETED.value
        document.processing_notes = (
            " ".join(filter(None, [result.warning, embedding_warning, qdrant_warning])) or None
        )
        _set_stage(db, document, "completed")
        db.commit()
    finally:
        db.close()
