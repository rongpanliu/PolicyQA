from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class DocumentChunk(Record, Base):
    __tablename__ = "document_chunks"

    document_id: Mapped[str] = mapped_column(
        ForeignKey("policy_documents.id", ondelete="CASCADE"), index=True
    )
    parent_id: Mapped[str | None] = mapped_column(
        ForeignKey("document_chunks.id", ondelete="CASCADE"), index=True
    )
    ordinal: Mapped[int]
    section: Mapped[str | None] = mapped_column(String(255))
    page: Mapped[int | None]
    content: Mapped[str] = mapped_column(Text)
    is_parent: Mapped[bool] = mapped_column(index=True)
