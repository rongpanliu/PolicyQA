from sqlalchemy.orm import Session

from app.models.base import now
from app.models.citation import Citation
from app.models.conversation import Conversation
from app.models.message import ChatMessage
from app.repositories import chat_repository
from app.schemas.chat import ChatRequest
from app.schemas.conversation import ConversationDetail, MessageOut
from app.services.rag.rag_service import RAGAnswer


def save_chat(db: Session, payload: ChatRequest, result: RAGAnswer) -> tuple[str, str]:
    if payload.conversation_id:
        conversation = chat_repository.get_conversation(db, payload.conversation_id)
        conversation.updated_at = now()
    else:
        conversation = Conversation(title=payload.question[:50])
        db.add(conversation)
        db.flush()
    db.add(ChatMessage(
        conversation_id=conversation.id, role="user", content=payload.question
    ))
    db.flush()
    reply = ChatMessage(
        conversation_id=conversation.id, role="assistant", content=result.answer,
        refused=result.refused, latency_ms=result.latency_ms, trace=result.trace,
    )
    db.add(reply)
    db.flush()
    db.add_all([Citation(message_id=reply.id, **item) for item in result.citations])
    db.commit()
    return conversation.id, reply.id


def conversation_detail(db: Session, conversation_id: str) -> ConversationDetail:
    conversation = chat_repository.get_conversation(db, conversation_id)
    messages = [
        MessageOut(
            id=row.id, role=row.role, content=row.content, refused=row.refused,
            created_at=row.created_at, citations=citations,
        )
        for row, citations in chat_repository.messages_with_citations(db, conversation_id)
    ]
    return ConversationDetail(
        id=conversation.id, title=conversation.title,
        updated_at=conversation.updated_at, messages=messages,
    )


def remove_conversation(db: Session, conversation_id: str) -> None:
    db.delete(chat_repository.get_conversation(db, conversation_id))
    db.commit()
