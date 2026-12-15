from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.app.models import QuizAnswer, QuizSession
from backend.app.repositories import DocumentRepository, QuizRepository


class QuizController:
    def __init__(self, db: Session):
        self.documents = DocumentRepository(db)
        self.quizzes = QuizRepository(db)

    def stage_completed(self, student_id: int, document_id: int,
                        topic: str, rows: list[dict]) -> QuizSession:
        """Use trusted graph history. Caller owns commit and rollback."""
        doc = self.documents.get_by_id(document_id)
        if doc is None or doc.student_id != student_id:
            raise ValueError("Document not found.")
        if not 1 <= len(rows) <= 30 or not topic.strip():
            raise ValueError("Invalid quiz.")
        answers = []
        for number, row in enumerate(rows, 1):
            selected, correct = row["selected"], row["correct_index"]
            if len(row["options"]) != 4 or any(
                type(i) is not int or not 0 <= i <= 3 for i in (selected, correct)
            ):
                raise ValueError("Invalid quiz options or indices.")
            answers.append(QuizAnswer(
                question_number=number, question=row["question"], options=row["options"],
                selected_index=selected, correct_index=correct, is_correct=selected == correct,
                difficulty=row["difficulty"], explanation=row["explanation"],
                file_name=doc.file_name, page_number=row["page_number"],
            ))
        return self.quizzes.create(QuizSession(
            student_id=student_id, document_id=document_id, topic=topic.strip()[:255],
            total_questions=len(answers), score=sum(a.is_correct for a in answers),
            status="completed", completed_at=datetime.now(timezone.utc).replace(tzinfo=None),
            answers=answers,
        ))

    def get_quiz(self, student_id: int, quiz_id: int) -> QuizSession:
        quiz = self.quizzes.get_with_answers(quiz_id, student_id)
        if quiz is None:
            raise ValueError("Quiz not found.")
        return quiz

    def get_history(self, student_id: int) -> list[QuizSession]:
        return self.quizzes.get_completed_quizzes(student_id)

    def get_statistics(self, student_id: int) -> dict:
        return self.quizzes.get_statistics(student_id)
