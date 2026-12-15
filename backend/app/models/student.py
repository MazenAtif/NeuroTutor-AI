from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from backend.app.database.base import Base


if TYPE_CHECKING:

    from .conversation import Conversation
    from .document import Document
    from .quiz_session import QuizSession


class Student(Base):

    __tablename__ = "students"

    # ==========================================
    # Columns
    # ==========================================

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now()
    )

    # ==========================================
    # Relationships
    # ==========================================

    conversations: Mapped[list[Conversation]] = relationship(
        back_populates="student",
        cascade="all, delete-orphan"
    )

    documents: Mapped[list[Document]] = relationship(
        back_populates="student",
        cascade="all, delete-orphan"
    )

    quiz_sessions: Mapped[list[QuizSession]] = relationship(
        back_populates="student",
        cascade="all, delete-orphan"
    )