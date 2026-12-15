from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.models import QuizAnswer, QuizSession
from .base_repository import BaseRepository


class QuizRepository(BaseRepository[QuizSession]):
    def __init__(self, db: Session):
        super().__init__(db, QuizSession)

    def get_by_student(self, student_id: int) -> list[QuizSession]:
        statement = (
            select(QuizSession)
            .where(QuizSession.student_id == student_id)
            .order_by(QuizSession.id.desc())
        )
        return list(self.db.scalars(statement))

    def get_with_answers(self, quiz_id: int, student_id: int) -> QuizSession | None:
        statement = (
            select(QuizSession)
            .where(QuizSession.id == quiz_id, QuizSession.student_id == student_id)
            .options(selectinload(QuizSession.answers))
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(statement)

    def add_answer(self, answer: QuizAnswer) -> QuizAnswer:
        self.db.add(answer)
        self.db.flush()
        return answer

    def get_completed_quizzes(self, student_id: int) -> list[QuizSession]:
        statement = select(QuizSession).where(
            QuizSession.student_id == student_id, QuizSession.status == "completed"
        ).order_by(QuizSession.id.desc())
        return list(self.db.scalars(statement))

    def get_statistics(self, student_id: int) -> dict[str, int | float]:
        statement = select(
            func.count(QuizSession.id),
            func.coalesce(func.sum(QuizSession.total_questions), 0),
            func.coalesce(func.sum(QuizSession.score), 0),
        ).where(QuizSession.student_id == student_id, QuizSession.status == "completed")
        count, total, correct = self.db.execute(statement).one()
        return {
            "total_quizzes": count,
            "total_questions": total,
            "correct_answers": correct,
            "wrong_answers": total - correct,
            "accuracy": round(100 * correct / total, 2) if total else 0.0,
        }
