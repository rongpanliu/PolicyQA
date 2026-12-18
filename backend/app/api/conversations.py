from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.repositories import chat_repository
from app.schemas.conversation import ConversationDetail, ConversationOut
from app.services import chat_service

router = APIRouter(prefix="/chat/conversations", tags=["会话管理"])


@router.get("", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_session)):
    return chat_repository.list_conversations(db)


@router.get("/{conversation_id}", response_model=ConversationDetail)
def conversation_detail(conversation_id: str, db: Session = Depends(get_session)):
    return chat_service.conversation_detail(db, conversation_id)


@router.delete("/{conversation_id}", status_code=204)
def remove_conversation(conversation_id: str, db: Session = Depends(get_session)):
    chat_service.remove_conversation(db, conversation_id)
