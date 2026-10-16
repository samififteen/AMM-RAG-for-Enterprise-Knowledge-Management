"""
Document service layer.

Visibility rule: ADMIN/MANAGER see every document; everyone else sees
documents they own OR documents explicitly granted to their role via a
`DocumentPermission` row (Phase 12). This is the same rule enforced at
the Qdrant layer (app/retrieval/vector_store.py) — one authorization
policy, checked consistently at both the relational and vector layers,
rather than two implementations that could drift apart.
"""
import logging
import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk, DocumentPermission
from app.models.enums import DocumentStatus
from app.models.user import Role, User

logger = logging.getLogger("amm_rag.documents")

_ELEVATED_ROLES = {"ADMIN", "MANAGER"}


def create_document(
    db: Session,
    *,
    owner: User,
    file_name: str,
    file_type: str,
    storage_path: str,
    status_: str = DocumentStatus.UPLOADED.value,
    error_message: str | None = None,
) -> Document:
    document = Document(
        file_name=file_name,
        file_type=file_type,
        storage_path=storage_path,
        owner_id=owner.id,
        status=status_,
        error_message=error_message,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def _granted_document_ids_for_role(role_name: str):
    return (
        select(DocumentPermission.document_id)
        .join(Role, DocumentPermission.role_id == Role.id)
        .where(Role.name == role_name)
    )


def _user_has_document_grant(db: Session, document_id: uuid.UUID, role_name: str) -> bool:
    stmt = (
        select(DocumentPermission.id)
        .join(Role, DocumentPermission.role_id == Role.id)
        .where(DocumentPermission.document_id == document_id, Role.name == role_name)
    )
    return db.scalar(stmt) is not None


def list_documents_for_user(db: Session, user: User) -> list[Document]:
    if user.role.name in _ELEVATED_ROLES:
        stmt = select(Document).order_by(Document.created_at.desc())
        return list(db.scalars(stmt))

    stmt = (
        select(Document)
        .where(or_(Document.owner_id == user.id, Document.id.in_(_granted_document_ids_for_role(user.role.name))))
        .order_by(Document.created_at.desc())
    )
    return list(db.scalars(stmt))


def get_document_or_404(db: Session, document_id: uuid.UUID, user: User) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    is_owner = document.owner_id == user.id
    is_elevated = user.role.name in _ELEVATED_ROLES
    has_grant = (not is_owner and not is_elevated) and _user_has_document_grant(db, document_id, user.role.name)
    if not (is_owner or is_elevated or has_grant):
        # 404, not 403 — don't reveal that a document you can't see exists.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    return document


def ensure_can_modify(document: Document, user: User, action: str = "modify") -> None:
    """Used by delete/reindex/permission-management — all are mutating
    operations that require ownership or ADMIN, stricter than the
    view/grant visibility check above."""
    is_owner = document.owner_id == user.id
    is_admin = user.role.name == "ADMIN"
    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Only the document owner or an ADMIN can {action} this document.",
        )


def delete_document(db: Session, document: Document) -> None:
    db.delete(document)
    db.commit()


# ---- Document permission grants (Phase 12) ----

def grant_document_permission(db: Session, document: Document, role: Role) -> DocumentPermission:
    existing = db.scalar(
        select(DocumentPermission).where(
            DocumentPermission.document_id == document.id,
            DocumentPermission.role_id == role.id,
        )
    )
    if existing:
        return existing
    permission = DocumentPermission(document_id=document.id, role_id=role.id)
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return permission


def list_document_permissions(db: Session, document: Document) -> list[DocumentPermission]:
    stmt = select(DocumentPermission).where(DocumentPermission.document_id == document.id)
    return list(db.scalars(stmt))


def get_document_permission_or_404(db: Session, document: Document, permission_id: uuid.UUID) -> DocumentPermission:
    permission = db.get(DocumentPermission, permission_id)
    if permission is None or permission.document_id != document.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Permission grant not found.")
    return permission


def revoke_document_permission(db: Session, permission: DocumentPermission) -> None:
    db.delete(permission)
    db.commit()


def sync_chunk_allowed_roles(db: Session, document: Document) -> None:
    """
    Recomputes `allowed_roles` on every chunk of `document` from its
    current DocumentPermission grants, and pushes the same value into
    Qdrant's payload for already-indexed chunks — so a permission
    change takes effect on the next search immediately, without needing
    a full reindex (re-extraction/re-embedding).
    """
    from app.retrieval.vector_store import VectorStoreError, get_vector_store

    permissions = list_document_permissions(db, document)
    role_names = sorted({p.role.name for p in permissions})

    chunks = list(db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id)))
    for chunk in chunks:
        chunk.allowed_roles = role_names
    db.commit()

    point_ids = [str(c.id) for c in chunks if c.qdrant_point_id]
    if point_ids:
        try:
            get_vector_store().update_allowed_roles(point_ids, role_names)
        except VectorStoreError as exc:
            logger.warning(
                "Could not sync allowed_roles to Qdrant for document %s: %s", document.id, exc
            )
