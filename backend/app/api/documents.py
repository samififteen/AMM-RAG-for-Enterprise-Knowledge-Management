"""
POST   /api/documents/upload
GET    /api/documents
GET    /api/documents/{id}
GET    /api/documents/{id}/chunks
DELETE /api/documents/{id}
POST   /api/documents/{id}/reindex
POST   /api/documents/{id}/permissions        -- grant a role access (ADMIN)
GET    /api/documents/{id}/permissions        -- list grants (owner or ADMIN)
DELETE /api/documents/{id}/permissions/{id}   -- revoke a grant (ADMIN)
"""
import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.database.session import get_db
from app.ingestion.validation import (
    ContentMismatchError,
    UnsupportedFileTypeError,
    validate_content_matches_extension,
    validate_extension,
)
from app.models.document import DocumentChunk
from app.models.enums import DocumentStatus
from app.models.user import User
from app.retrieval.vector_store import VectorStoreError, get_vector_store
from app.schemas.admin import DocumentPermissionRead, GrantDocumentPermissionRequest
from app.schemas.document import DocumentChunkRead, DocumentRead
from app.services import admin_service, document_service, extraction_service
from app.services.storage import FileTooLargeError, delete_file, save_upload

logger = logging.getLogger("amm_rag.documents")
router = APIRouter()


@router.post("/upload", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentRead:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file name provided.")

    try:
        extension = validate_extension(file.filename)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    try:
        storage_path, size_bytes, header_bytes = await save_upload(file, extension)
    except FileTooLargeError as exc:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc))

    if size_bytes == 0:
        delete_file(storage_path)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    # Content sniff runs after the file is saved (it needs the bytes we
    # already streamed to disk). A mismatch doesn't reject the request —
    # spec section 4/27: "do not silently fail", "track ingestion status
    # and errors" — so we record it as a FAILED document instead of a
    # generic 400, matching the UPLOADED/PROCESSING/COMPLETED/FAILED
    # lifecycle the rest of the pipeline (Phase 4+) will also use.
    document_status = DocumentStatus.UPLOADED.value
    error_message = None
    try:
        validate_content_matches_extension(header_bytes, extension)
    except ContentMismatchError as exc:
        document_status = DocumentStatus.FAILED.value
        error_message = str(exc)

    document = document_service.create_document(
        db,
        owner=current_user,
        file_name=file.filename,
        file_type=extension.lstrip("."),
        storage_path=storage_path,
        status_=document_status,
        error_message=error_message,
    )

    if document_status == DocumentStatus.UPLOADED.value:
        # Extraction (Phase 4) runs after the response — the upload
        # request itself stays fast regardless of file size. A document
        # that already failed content validation is never queued; there's
        # nothing an extractor could do with content that doesn't match
        # its own extension.
        #
        # Seed a stage immediately so the UI has something to render
        # from the very first poll ("0% · Queued") instead of an empty
        # bar until the background task picks up.
        document.processing_stage = "Queued for processing"
        db.commit()
        background_tasks.add_task(extraction_service.process_document_background, document.id)

    return DocumentRead.model_validate(document)


@router.get("", response_model=list[DocumentRead])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentRead]:
    documents = document_service.list_documents_for_user(db, current_user)
    return [DocumentRead.model_validate(d) for d in documents]


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentRead:
    document = document_service.get_document_or_404(db, document_id, current_user)
    return DocumentRead.model_validate(document)


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkRead])
def list_document_chunks(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentChunkRead]:
    document = document_service.get_document_or_404(db, document_id, current_user)
    stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.sequence_index)
    )
    chunks = db.scalars(stmt).all()
    return [DocumentChunkRead.from_chunk(c) for c in chunks]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    document = document_service.get_document_or_404(db, document_id, current_user)
    document_service.ensure_can_modify(document, current_user, action="delete")

    try:
        get_vector_store().delete_by_document(document.id)
    except VectorStoreError as exc:
        # Don't block a user-requested deletion on Qdrant being
        # temporarily unreachable — log it so orphaned points can be
        # cleaned up later; the Postgres row (the source of truth for
        # what documents exist) is still removed either way.
        logger.warning("Could not delete Qdrant points for document %s: %s", document_id, exc)

    delete_file(document.storage_path)
    document_service.delete_document(db, document)


@router.post("/{document_id}/reindex", response_model=DocumentRead)
def reindex_document(
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentRead:
    """
    Re-runs extraction -> chunking -> embedding -> Qdrant upsert for an
    already-uploaded document. Was a documented 501 through Phase 5 —
    now that the full pipeline exists (Phase 6), this actually works:
    `process_document_background` clears the document's existing chunks
    and vectors first, then reprocesses from the stored file, exactly
    like a first-time upload.
    """
    document = document_service.get_document_or_404(db, document_id, current_user)
    document_service.ensure_can_modify(document, current_user, action="reindex")

    document.status = DocumentStatus.PROCESSING.value
    # Reset the bar for the new run — progress is monotonic within a run,
    # so the rewind has to happen here, before the background task starts.
    document.processing_progress = 0
    document.processing_stage = "Queued for processing"
    db.commit()
    background_tasks.add_task(extraction_service.process_document_background, document.id)
    return DocumentRead.model_validate(document)


@router.post("/{document_id}/permissions", response_model=DocumentPermissionRead, status_code=status.HTTP_201_CREATED)
def grant_permission(
    document_id: uuid.UUID,
    payload: GrantDocumentPermissionRequest,
    current_user: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> DocumentPermissionRead:
    """
    Grants a role access to a document beyond its owner — this is what
    makes `DocumentChunk.allowed_roles` (schema-ready since Phase 5,
    unused until now) and the Qdrant authorization filter's `allowed_roles`
    branch (Phase 6) actually mean something. Restricted to ADMIN: an
    access grant is a security decision, not something a document owner
    should be able to hand out unilaterally.
    """
    document = document_service.get_document_or_404(db, document_id, current_user)
    role = admin_service.get_role_by_name_or_404(db, payload.role)
    permission = document_service.grant_document_permission(db, document, role)
    document_service.sync_chunk_allowed_roles(db, document)
    return DocumentPermissionRead.from_permission(permission)


@router.get("/{document_id}/permissions", response_model=list[DocumentPermissionRead])
def list_permissions(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentPermissionRead]:
    document = document_service.get_document_or_404(db, document_id, current_user)
    permissions = document_service.list_document_permissions(db, document)
    return [DocumentPermissionRead.from_permission(p) for p in permissions]


@router.delete("/{document_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_permission(
    document_id: uuid.UUID,
    permission_id: uuid.UUID,
    current_user: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> None:
    document = document_service.get_document_or_404(db, document_id, current_user)
    permission = document_service.get_document_permission_or_404(db, document, permission_id)
    document_service.revoke_document_permission(db, permission)
    document_service.sync_chunk_allowed_roles(db, document)
