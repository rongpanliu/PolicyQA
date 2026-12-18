from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    updated_at: datetime


class CitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_id: str
    document_id: str
    filename: str
    section: str | None
    page: int | None
    quote: str
    score: float
    label: str


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    refused: bool
    created_at: datetime
    citations: list[CitationOut]


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]
