from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class Citation(Record, Base):
    __tablename__ = "citations"

    message_id: Mapped[str] = mapped_column(
        ForeignKey("chat_messages.id", ondelete="CASCADE"), index=True
    )
    # 记录引用时的来源快照，文档被删除后仍可查看。
    document_id: Mapped[str] = mapped_column(String(36))
    chunk_id: Mapped[str] = mapped_column(String(36))
    filename: Mapped[str] = mapped_column(String(255))
    section: Mapped[str | None] = mapped_column(String(255))
    page: Mapped[int | None]
    quote: Mapped[str] = mapped_column(Text)
    score: Mapped[float]
    label: Mapped[str] = mapped_column(String(16))
