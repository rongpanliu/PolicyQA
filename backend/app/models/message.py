from sqlalchemy import JSON, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class ChatMessage(Record, Base):
    __tablename__ = "chat_messages"

    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(Enum("user", "assistant"))
    content: Mapped[str] = mapped_column(Text)
    refused: Mapped[bool] = mapped_column(default=False)
    latency_ms: Mapped[int | None]
    trace: Mapped[dict | None] = mapped_column(JSON)
