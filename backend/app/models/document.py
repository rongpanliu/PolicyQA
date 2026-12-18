from datetime import date

from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class PolicyDocument(Record, Base):
    __tablename__ = "policy_documents"

    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    content_type: Mapped[str] = mapped_column(String(128))
    topic: Mapped[str | None] = mapped_column(String(100), index=True)
    effective_date: Mapped[date | None] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "processing", "ready", "failed"), default="pending", index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text)
    chunk_count: Mapped[int] = mapped_column(default=0)
    index_version: Mapped[int] = mapped_column(default=1)
