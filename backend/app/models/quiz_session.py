from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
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
    from .document import Document
    from .quiz_answer import QuizAnswer


class QuizSession(Base):

    __tablename__ = "quiz_sessions"

    __table_args__ = (
        CheckConstraint(
            "total_questions > 0",
            name="positive_total_questions"
        ),
        CheckConstraint(
            "score >= 0 AND score <= total_questions",
            name="valid_quiz_score"
        ),
        CheckConstraint(
            "status IN ('in_progress', 'completed', 'cancelled')",
            name="valid_quiz_status"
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

    document_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "documents.id",
            ondelete="SET NULL"
        ),
        index=True,
        nullable=True
    )

    topic: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    total_questions: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    score: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="in_progress"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now()
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    # Relationships

    student: Mapped[Student] = relationship(
        back_populates="quiz_sessions"
    )

    document: Mapped[Document | None] = relationship(
        back_populates="quiz_sessions"
    )

    answers: Mapped[list[QuizAnswer]] = relationship(
        back_populates="quiz_session",
        cascade="all, delete-orphan",
        order_by="QuizAnswer.question_number"
    )

    # Computed Properties

    @property
    def percentage(self) -> float:

        return round(
            (self.score / self.total_questions) * 100,
            2
        )