from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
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
    from .quiz_session import QuizSession


class Document(Base):

    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "file_hash",
            name="unique_student_document"
        ),
    )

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

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_hash: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False
    )

    total_pages: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    total_chunks: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now()
    )

    # Relationships

    student: Mapped[Student] = relationship(
        back_populates="documents"
    )

    quiz_sessions: Mapped[list[QuizSession]] = relationship(
        back_populates="document"
    )