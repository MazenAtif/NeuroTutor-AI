from datetime import datetime
from unittest import TestCase, main

from pydantic import ValidationError

from backend.app.models import Student
from backend.app.schemas.chat_schema import ChatRequest, ChatResponse
from backend.app.schemas.common_schema import Citation
from backend.app.schemas.conversation_schema import ConversationCreate
from backend.app.schemas.dashboard_schema import DashboardResponse
from backend.app.schemas.document_schema import DocumentResponse
from backend.app.schemas.quiz_schema import QuizChoice
from backend.app.schemas.student_schema import StudentCreate, StudentResponse


class SchemaTests(TestCase):
    def test_names_and_orm(self):
        self.assertEqual(StudentCreate(name=" Ahmed ").name, "Ahmed")
        self.assertEqual(ConversationCreate().title, "New Conversation")
        student = Student(id=1, name="Ahmed", created_at=datetime.now())
        self.assertEqual(StudentResponse.model_validate(student).id, 1)
        with self.assertRaises(ValidationError):
            StudentCreate(name="   ")

    def test_invalid_inputs(self):
        for question, size in [(" ", 1), ("Quiz", 0), ("Quiz", 31)]:
            with self.assertRaises(ValidationError):
                ChatRequest(document_id=1, question=question, quiz_size=size)
        for value in [True, -1, 4, "2"]:
            with self.assertRaises(ValidationError):
                QuizChoice(document_id=1, choice=value)
        with self.assertRaises(ValidationError):
            QuizChoice(document_id=1, choice=0, correct_index=0)

    def test_citations(self):
        for page in [2, "2-5"]:
            self.assertEqual(Citation(file_name="Lecture.pdf", page_number=page).page_number, page)

    def test_pending_answer_hidden(self):
        result = ChatResponse(
            answer="Quiz", intent="quiz", confidence=0.9, requires_fallback=False, sources=[],
            quiz=dict(number=1, total=2, difficulty="easy", question="Which model?",
                      options=["CNN", "RNN", "GRU", "LSTM"], correct_index=0),
        )
        self.assertNotIn("correct_index", result.model_dump()["quiz"])

    def test_dashboard_and_document(self):
        doc = DocumentResponse(id=1, student_id=1, file_name="Lecture.pdf",
                               total_pages=55, total_chunks=56, file_hash="internal")
        self.assertNotIn("file_hash", doc.model_dump())
        result = DashboardResponse(
            student_id=1, student_name="Ahmed", total_documents=1, total_conversations=0,
            quiz_statistics=dict(total_quizzes=0, total_questions=0, correct_answers=0,
                                 wrong_answers=0, accuracy=0), recent_quizzes=[],
        )
        self.assertEqual(result.quiz_statistics.accuracy, 0)


if __name__ == "__main__":
    main(verbosity=2)
