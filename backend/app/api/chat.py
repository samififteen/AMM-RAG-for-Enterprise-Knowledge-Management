"""
POST   /api/chat/query
GET    /api/chat/conversations
GET    /api/chat/conversations/{id}
DELETE /api/chat/conversations/{id}
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.logs import AgentExecution, QueryLog, VerificationResult
from app.models.user import User
from app.schemas.chat import (
    ChatQueryRequest,
    ChatQueryResponse,
    ConversationDetailRead,
    ConversationRead,
    MessageRead,
)
from app.services import chat_service
from app.services.rag import amm_rag, baseline
from app.services.rag.baseline import RagPipelineError

router = APIRouter()


def _run_baseline(payload: ChatQueryRequest, current_user: User, query_log: QueryLog, db: Session):
    result = baseline.answer_query(payload.query, current_user, top_k=payload.top_k)
    query_log.final_answer = result.answer
    query_log.latency_ms = result.latency_ms
    query_log.status = "completed"
    return result.answer, [c.to_dict() for c in result.citations], None, None, result.latency_ms, None


def _run_amm_rag(payload: ChatQueryRequest, current_user: User, query_log: QueryLog, db: Session):
    result = amm_rag.answer_query(payload.query, current_user, top_k=payload.top_k)

    query_log.final_answer = result.answer
    query_log.latency_ms = result.latency_ms
    query_log.status = "completed"
    query_log.intent = result.intent
    query_log.required_modalities = result.required_modalities
    query_log.confidence_score = result.confidence_score
    db.flush()

    db.add(VerificationResult(
        query_log_id=query_log.id,
        evidence_quality=result.evidence_quality,
        contradictions=result.explanation.get("contradictions", []),
        supporting_source_ids=[c["chunk_id"] for c in result.citations],
        verification_reason=result.explanation.get("verification_reason", ""),
    ))
    for step in result.agent_trace:
        db.add(AgentExecution(
            query_log_id=query_log.id,
            agent_name=step["agent"],
            status=step["status"],
            latency_ms=step["latency_ms"],
            output_summary={"summary": step["summary"]},
        ))

    return result.answer, result.citations, result.confidence_score, result.explanation, result.latency_ms, result.agent_trace


@router.post("/query", response_model=ChatQueryResponse)
def query(
    payload: ChatQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatQueryResponse:
    conversation = chat_service.get_or_create_conversation(
        db, current_user, payload.conversation_id, title_hint=payload.query
    )
    chat_service.add_message(db, conversation, role="user", content=payload.query)

    query_log = QueryLog(
        user_id=current_user.id,
        query_text=payload.query,
        pipeline=payload.pipeline,
        status="pending",
    )
    db.add(query_log)
    db.flush()

    runner = _run_amm_rag if payload.pipeline == "amm_rag" else _run_baseline
    try:
        answer_text, citations, confidence, explanation, latency_ms, agent_trace = runner(payload, current_user, query_log, db)
    except RagPipelineError as exc:
        query_log.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not generate an answer: {exc}",
        )

    assistant_message = chat_service.add_message(
        db,
        conversation,
        role="assistant",
        content=answer_text,
        citations=citations,
        pipeline=payload.pipeline,
        confidence_score=confidence,
    )
    db.commit()

    return ChatQueryResponse(
        conversation_id=conversation.id,
        message=MessageRead.model_validate(assistant_message),
        latency_ms=latency_ms,
        pipeline=payload.pipeline,
        explanation=explanation,
        agent_trace=agent_trace,
    )


@router.get("/conversations", response_model=list[ConversationRead])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationRead]:
    conversations = chat_service.list_conversations_for_user(db, current_user)
    return [ConversationRead.model_validate(c) for c in conversations]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailRead)
def get_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailRead:
    conversation = chat_service.get_conversation_or_404(db, conversation_id, current_user)
    messages = chat_service.get_ordered_messages(db, conversation_id)
    return ConversationDetailRead(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        messages=[MessageRead.model_validate(m) for m in messages],
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    chat_service.delete_conversation(db, conversation_id, current_user)
