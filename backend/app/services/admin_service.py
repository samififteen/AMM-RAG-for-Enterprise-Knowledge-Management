"""
Admin service layer — user listing, role changes, and analytics
aggregation. Every route that calls into this is already gated by
`require_role("ADMIN")` (app/api/deps.py); this module doesn't
re-check permissions itself.
"""
import uuid
from collections import Counter

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.document import Document
from app.models.chat import Message
from app.models.enums import DocumentStatus
from app.models.logs import AgentExecution, QueryLog
from app.models.user import Role, User

settings = get_settings()


def list_all_users(db: Session) -> list[User]:
    stmt = select(User).order_by(User.created_at.desc())
    return list(db.scalars(stmt))


def get_role_by_name_or_404(db: Session, role_name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role '{role_name}'.",
        )
    return role


def change_user_role(db: Session, user_id: uuid.UUID, new_role_name: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    role = get_role_by_name_or_404(db, new_role_name)
    user.role_id = role.id
    db.commit()
    db.refresh(user)
    return user


def get_admin_stats(db: Session, top_n: int = 5) -> dict:
    """
    Aggregates the numbers spec section 13's admin dashboard lists.
    Everything here reads data that earlier phases already write —
    QueryLog (Phase 7), AgentExecution (the final phase), Message
    citations (Phase 7) — nothing new is tracked just for this endpoint.
    """
    total_documents = db.scalar(select(func.count()).select_from(Document)) or 0
    total_users = db.scalar(select(func.count()).select_from(User)) or 0
    total_queries = db.scalar(select(func.count()).select_from(QueryLog)) or 0

    average_confidence = db.scalar(
        select(func.avg(QueryLog.confidence_score)).where(QueryLog.confidence_score.is_not(None))
    )

    low_confidence_queries = db.scalar(
        select(func.count())
        .select_from(QueryLog)
        .where(QueryLog.confidence_score.is_not(None))
        .where(QueryLog.confidence_score < settings.CONFIDENCE_MEDIUM_THRESHOLD)
    ) or 0

    failed_ingestion_jobs = db.scalar(
        select(func.count()).select_from(Document).where(Document.status == DocumentStatus.FAILED.value)
    ) or 0

    status_rows = db.execute(
        select(Document.status, func.count()).group_by(Document.status)
    ).all()
    document_status_breakdown = {row[0]: row[1] for row in status_rows}

    # Most-queried documents: derived from citations recorded on assistant
    # messages (Phase 7) — counted in Python since citations are a JSONB
    # array of objects, not a normalized table.
    citation_rows = db.scalars(
        select(Message.citations).where(Message.citations.is_not(None))
    ).all()
    document_counter: Counter[tuple[str, str]] = Counter()
    for citations in citation_rows:
        for citation in citations or []:
            key = (citation.get("document_id"), citation.get("file_name"))
            if key[0]:
                document_counter[key] += 1
    most_queried_documents = [
        {"document_id": doc_id, "file_name": file_name, "count": count}
        for (doc_id, file_name), count in document_counter.most_common(top_n)
    ]

    # Most-used modalities: from QueryLog.required_modalities (Phase 8's
    # Query Understanding Agent output), flattened and counted.
    modality_rows = db.scalars(
        select(QueryLog.required_modalities).where(QueryLog.required_modalities.is_not(None))
    ).all()
    modality_counter: Counter[str] = Counter()
    for modalities in modality_rows:
        modality_counter.update(modalities or [])
    most_used_modalities = [
        {"modality": modality, "count": count} for modality, count in modality_counter.most_common()
    ]

    agent_rows = db.execute(
        select(
            AgentExecution.agent_name,
            func.avg(AgentExecution.latency_ms).label("avg_latency_ms"),
            func.sum(case((AgentExecution.status == "completed", 1), else_=0)).label("completed_count"),
            func.sum(case((AgentExecution.status == "failed", 1), else_=0)).label("failed_count"),
        ).group_by(AgentExecution.agent_name)
    ).all()
    agent_execution_stats = [
        {
            "agent_name": row.agent_name,
            "avg_latency_ms": float(row.avg_latency_ms or 0.0),
            "completed_count": row.completed_count or 0,
            "failed_count": row.failed_count or 0,
        }
        for row in agent_rows
    ]

    return {
        "total_documents": total_documents,
        "total_users": total_users,
        "total_queries": total_queries,
        "average_confidence": float(average_confidence) if average_confidence is not None else None,
        "low_confidence_queries": low_confidence_queries,
        "failed_ingestion_jobs": failed_ingestion_jobs,
        "document_status_breakdown": document_status_breakdown,
        "most_queried_documents": most_queried_documents,
        "most_used_modalities": most_used_modalities,
        "agent_execution_stats": agent_execution_stats,
    }
