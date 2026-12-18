from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models.citation import Citation
from app.models.conversation import Conversation
from app.models.message import ChatMessage


def get_conversation(db: Session, conversation_id: str) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if not conversation:
        raise BusinessError("会话不存在", 404)
    return conversation


def list_conversations(db: Session):
    return db.scalars(select(Conversation).order_by(Conversation.updated_at.desc())).all()


def messages_with_citations(db: Session, conversation_id: str):
    messages = db.scalars(
        select(ChatMessage).where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at, ChatMessage.role.desc())
    ).all()
    citations = defaultdict(list)
    rows = db.scalars(
        select(Citation).join(ChatMessage, Citation.message_id == ChatMessage.id)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(Citation.created_at)
    )
    for row in rows:
        citations[row.message_id].append(row)
    return [(message, citations[message.id]) for message in messages]
