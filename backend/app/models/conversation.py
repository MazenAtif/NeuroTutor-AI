from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from backend.app.database.base import Base


if TYPE_CHECKING:

    from .student import Student
    from .message import Message


class Conversation(Base):

    __tablename__ = "conversations"

    # ==========================================
    # Columns
    # ==========================================

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey(
            "students.id",
            ondelete="CASCADE"
        ),
        index=True,
        nullable=False
    )

    thread_id: Mapped[str] = mapped_column(
        String(36),
        default=lambda: str(uuid4()),
        unique=True,
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(200),
        default="New Conversation"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now()
    )

    # ==========================================
    # Relationships
    # ==========================================

    student: Mapped[Student] = relationship(
        back_populates="conversations"
    )

    messages: Mapped[list[Message]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.id"
    )