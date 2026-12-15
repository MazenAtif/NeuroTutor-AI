from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    Text,
    JSON,
    DateTime,
    ForeignKey,
    CheckConstraint,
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

    from .quiz_session import QuizSession


class QuizAnswer(Base):

    __tablename__ = "quiz_answers"

    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name="valid_difficulty"
        ),
        CheckConstraint(
            "selected_index BETWEEN 0 AND 3",
            name="valid_selected_index"
        ),
        CheckConstraint(
            "correct_index BETWEEN 0 AND 3",
            name="valid_correct_index"
        ),
        UniqueConstraint(
            "quiz_id",
            "question_number",
            name="unique_quiz_question"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    quiz_id: Mapped[int] = mapped_column(
        ForeignKey(
            "quiz_sessions.id",
            ondelete="CASCADE"
        ),
        index=True,
        nullable=False
    )

    question_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    question: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    options: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False
    )

    selected_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    correct_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    is_correct: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    difficulty: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    explanation: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    file_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now()
    )

    # Relationships

    quiz_session: Mapped[QuizSession] = relationship(
        back_populates="answers"
    )