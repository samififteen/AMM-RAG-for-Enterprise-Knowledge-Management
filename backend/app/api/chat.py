"""
POST   /api/chat/query
POST   /api/chat/messages/{message_id}/explain
GET    /api/chat/conversations
GET    /api/chat/conversations/{id}
DELETE /api/chat/conversations/{id}
"""
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.chat import Message
from app.models.logs import AgentExecution, QueryLog, VerificationResult
from app.models.user import User
from app.schemas.chat import (
    ChatQueryRequest,
    ChatQueryResponse,
    ConversationDetailRead,
    ConversationRead,
    MessageExplanationRead,
    MessageRead,
)
from app.services import chat_service
from app.services.llm.base import LLMProviderError
from app.services.llm.factory import get_llm_provider
from app.services.rag import amm_rag, baseline
from app.services.rag.baseline import RagPipelineError

logger = logging.getLogger("amm_rag.chat")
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


_EXPLAIN_SYSTEM = (
    "You are the explanation engine inside an enterprise document-Q&A "
    "assistant (a RAG system). The assistant has already answered a user's "
    "question; you receive that question, the answer, its confidence score, "
    "and the exact sources it cited. Write a clear, plain-language "
    "explanation of WHY the answer is what it is: which sources support "
    "which part of it, what the confidence score means for how much to "
    "trust it, and any caveat the user should know. Constraints: 2-4 short "
    "paragraphs, natural prose only (no markdown headings, no bullets); "
    "use only the material provided — never introduce facts absent from "
    "the question, answer, or sources; do not simply restate the answer; "
    "if confidence is low, say plainly what would make it stronger."
)


def _citation_line(c: dict) -> str:
    parts = [f"[{c.get('number', '?')}] {c.get('file_name', 'unknown file')}"]
    if c.get("page_number") is not None:
        parts.append(f"page {c['page_number']}")
    if c.get("section"):
        parts.append(str(c["section"]))
    if c.get("slide_number") is not None:
        parts.append(f"slide {c['slide_number']}")
    if c.get("sheet_name"):
        sheet = str(c["sheet_name"])
        if c.get("cell_range"):
            sheet += f"!{c['cell_range']}"
        parts.append(sheet)
    if c.get("score") is not None:
        parts.append(f"retrieval score {c['score']:.2f}")
    return " — ".join(parts)


def _build_explain_prompt(question: str, message: Message) -> str:
    sources = message.citations or []
    lines = ["Question asked:", question.strip(), "", "Answer given:", message.content.strip(), ""]
    if message.confidence_score is not None:
        lines.append(f"Confidence score: {message.confidence_score:.2f}")
    else:
        lines.append("Confidence score: not computed (baseline pipeline, no verification step).")
    lines.append("")
    if sources:
        lines.append("Cited sources:")
        lines.extend(_citation_line(c) for c in sources)
    else:
        lines.append("Cited sources: none attached to this answer.")
    lines.extend(["", "Write the explanation now."])
    return "\n".join(lines)


def _fallback_explanation(question: str, message: Message) -> str:
    """Deterministic, clearly-labelled stand-in used when no LLM is
    reachable. It never claims model reasoning — it reports the same
    structural facts the answer itself carries, so the Explain button
    still tells the user something true instead of failing.
    """
    sources = message.citations or []
    files = sorted({str(c.get("file_name") or "an unnamed document") for c in sources})
    parts = [
        "The language model could not be reached, so this is a structural "
        "breakdown rather than a model-written explanation."
    ]
    if sources:
        parts.append(
            f"The answer drew on {len(sources)} cited passage(s) across "
            f"{len(files)} document(s): {', '.join(files)}. Each citation was "
            "retrieved by semantic similarity to the question, so the answer "
            "reflects what those passages say — re-reading them directly is "
            "the fastest way to verify it."
        )
    else:
        parts.append(
            "No sources are attached to this answer, so nothing in the "
            "knowledge base backs it — treat it with caution."
        )
    if message.confidence_score is not None:
        band = (
            "high"
            if message.confidence_score >= 0.85
            else "medium"
            if message.confidence_score >= 0.65
            else "low"
        )
        parts.append(
            f"Its confidence score of {message.confidence_score:.2f} is {band}, "
            "a measure of how well the retrieved evidence agreed — not a "
            "guarantee of correctness."
        )
    return " ".join(parts)


@router.post("/messages/{message_id}/explain", response_model=MessageExplanationRead)
def explain_message(
    message_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageExplanationRead:
    """
    Powers the chat's Explain button: asks the configured LLM — the
    spec default is Ollama serving a llama model (see
    app/services/llm/ollama_provider.py, LLM_MODEL=llama3.1) — to explain
    a stored answer in plain language.

    Degrades the way the rest of the app does: if no model is reachable
    the endpoint still returns 200 with a deterministic structural
    explanation and `fallback=true`, so the button always answers but
    never pretends a model wrote the text. Access mirrors conversation
    reads (owner or elevated role) via get_conversation_or_404.
    """
    message = db.get(Message, message_id)
    if message is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    # Reuses the conversation access check — explaining a message is
    # reading its thread, so the same owner/elevated-role rule applies.
    chat_service.get_conversation_or_404(db, message.conversation_id, current_user)
    if message.role != "assistant":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only assistant answers can be explained.",
        )

    question_message = chat_service.get_question_before(db, message)
    question = (question_message.content if question_message else "").strip()
    if not question:
        question = "(The original question is not available for this answer.)"

    prompt = _build_explain_prompt(question, message)
    try:
        provider = get_llm_provider()
        explanation = provider.generate(
            prompt, system=_EXPLAIN_SYSTEM, max_tokens=700, temperature=0.4
        ).strip()
    except LLMProviderError as exc:
        logger.warning("Explain fell back for message %s: %s", message_id, exc)
        return MessageExplanationRead(
            message_id=message.id,
            explanation=_fallback_explanation(question, message),
            model=None,
            fallback=True,
        )

    if not explanation:
        # A provider that answers with an empty string is as unusable as
        # one that is offline — same honest fallback, still no 500.
        logger.warning("Explain: model returned an empty explanation for message %s", message_id)
        return MessageExplanationRead(
            message_id=message.id,
            explanation=_fallback_explanation(question, message),
            model=None,
            fallback=True,
        )

    return MessageExplanationRead(
        message_id=message.id,
        explanation=explanation,
        model=provider.name(),
        fallback=False,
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
