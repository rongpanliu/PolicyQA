from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    content_type: str
    topic: str | None
    effective_date: date | None
    status: str
    error_message: str | None
    chunk_count: int
    index_version: int
    created_at: datetime


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    parent_id: str | None
    ordinal: int
    section: str | None
    page: int | None
    content: str
    is_parent: bool
