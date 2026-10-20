"""Chat service layer: conversation lifecycle and message persistence,
kept separate from app/api/chat.py the same way auth/document business
logic is kept out of their route handlers."""
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.chat import Conversation, Message
from app.models.user import User

_ELEVATED_ROLES = {"ADMIN", "MANAGER"}


def get_or_create_conversation(db: Session, user: User, conversation_id: uuid.UUID | None, title_hint: str) -> Conversation:
    if conversation_id is not None:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        is_owner = conversation.user_id == user.id
        if not (is_owner or user.role.name in _ELEVATED_ROLES):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        return conversation

    conversation = Conversation(user_id=user.id, title=title_hint[:255])
    db.add(conversation)
    db.flush()
    return conversation


def _next_sequence_index(db: Session, conversation_id: uuid.UUID) -> int:
    current_max = db.scalar(
        select(func.max(Message.sequence_index)).where(Message.conversation_id == conversation_id)
    )
    return (current_max or -1) + 1


def add_message(
    db: Session,
    conversation: Conversation,
    role: str,
    content: str,
    citations: list[dict] | None = None,
    pipeline: str | None = None,
    confidence_score: float | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation.id,
        sequence_index=_next_sequence_index(db, conversation.id),
        role=role,
        content=content,
        citations=citations,
        pipeline=pipeline,
        confidence_score=confidence_score,
    )
    db.add(message)
    db.flush()
    return message


def list_conversations_for_user(db: Session, user: User) -> list[Conversation]:
    stmt = select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.created_at.desc())
    return list(db.scalars(stmt))


def get_conversation_or_404(db: Session, conversation_id: uuid.UUID, user: User) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    is_owner = conversation.user_id == user.id
    if not (is_owner or user.role.name in _ELEVATED_ROLES):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return conversation


def get_question_before(db: Session, message: Message) -> Message | None:
    """The user message this assistant message was answering — the
    nearest preceding user row in the same conversation. Needed by the
    Explain endpoint for messages loaded from history, where the original
    question only exists in the thread, not on the answer row itself.
    """
    stmt = (
        select(Message)
        .where(
            Message.conversation_id == message.conversation_id,
            Message.role == "user",
            Message.sequence_index < message.sequence_index,
        )
        .order_by(Message.sequence_index.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def get_ordered_messages(db: Session, conversation_id: uuid.UUID) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence_index)
    )
    return list(db.scalars(stmt))


def delete_conversation(db: Session, conversation_id: uuid.UUID, user: User) -> None:
    """Delete a conversation and every message in it.

    The messages go with it through the ORM cascade declared on
    `Conversation.messages` (the FK also carries ondelete="CASCADE", so the
    row-level rule holds even outside this session).

    Ownership is enforced by `get_conversation_or_404`, which answers 404 —
    not 403 — for somebody else's conversation, so the API never confirms a
    conversation exists to a user who may not see it.
    """
    conversation = get_conversation_or_404(db, conversation_id, user)
    db.delete(conversation)
    db.commit()
