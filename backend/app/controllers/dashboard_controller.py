from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models import Conversation, Document, QuizSession
from backend.app.repositories import QuizRepository, StudentRepository


class DashboardController:
    def __init__(self, db: Session):
        self.db = db
        self.students = StudentRepository(db)
        self.quizzes = QuizRepository(db)

    def get_dashboard(self, student_id: int) -> dict:
        student = self.students.get_by_id(student_id)
        if student is None:
            raise ValueError("Student not found.")

        documents = self.db.scalar(
            select(func.count(Document.id)).where(Document.student_id == student_id)
        )
        conversations = self.db.scalar(
            select(func.count(Conversation.id)).where(Conversation.student_id == student_id)
        )
        recent = self.db.scalars(
            select(QuizSession)
            .where(QuizSession.student_id == student_id, QuizSession.status == "completed")
            .order_by(QuizSession.completed_at.desc(), QuizSession.id.desc())
            .limit(5)
        )
        return {
            "student_id": student.id,
            "student_name": student.name,
            "total_documents": documents,
            "total_conversations": conversations,
            "quiz_statistics": self.quizzes.get_statistics(student_id),
            "recent_quizzes": [
                {
                    "quiz_id": quiz.id,
                    "topic": quiz.topic,
                    "score": quiz.score,
                    "total_questions": quiz.total_questions,
                    "percentage": quiz.percentage,
                    "completed_at": quiz.completed_at,
                }
                for quiz in recent
            ],
        }
