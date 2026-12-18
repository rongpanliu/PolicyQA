from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Record


class Conversation(Record, Base):
    __tablename__ = "conversations"

    title: Mapped[str] = mapped_column(String(200))
