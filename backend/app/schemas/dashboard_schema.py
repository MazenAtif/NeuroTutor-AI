from datetime import datetime

from pydantic import BaseModel

from .quiz_schema import QuizStatistics


class RecentQuiz(BaseModel):
    quiz_id: int
    topic: str
    score: int
    total_questions: int
    percentage: float
    completed_at: datetime | None


class DashboardResponse(BaseModel):
    student_id: int
    student_name: str
    total_documents: int
    total_conversations: int
    quiz_statistics: QuizStatistics
    recent_quizzes: list[RecentQuiz]
