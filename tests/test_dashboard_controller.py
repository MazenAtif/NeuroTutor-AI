from datetime import datetime
from unittest import TestCase, main

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.controllers import DashboardController
from backend.app.database.base import Base
from backend.app.models import Conversation, Document, QuizSession, Student


class DashboardTests(TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db = Session(engine, expire_on_commit=False)
        self.addCleanup(self.db.close)
        self.db.add_all([Student(id=1, name="Ahmed"), Student(id=2, name="Omar")])
        self.db.commit()
        self.dashboard = DashboardController(self.db)

    def add_quiz(self, sid, day, score, total, status="completed"):
        self.db.add(QuizSession(
            student_id=sid, topic=f"Topic {day}", total_questions=total,
            score=score, status=status,
            completed_at=datetime(2026, 1, day) if status == "completed" else None,
        ))

    def test_empty_and_missing_student(self):
        data = self.dashboard.get_dashboard(1)
        self.assertEqual(data["recent_quizzes"], [])
        self.assertEqual(data["quiz_statistics"]["accuracy"], 0)
        with self.assertRaises(ValueError):
            self.dashboard.get_dashboard(99)

    def test_weighted_accuracy_and_isolation(self):
        self.add_quiz(1, 1, 1, 1)
        self.add_quiz(1, 2, 1, 3)
        self.add_quiz(1, 3, 0, 4, "in_progress")
        self.add_quiz(1, 4, 0, 4, "cancelled")
        self.add_quiz(2, 5, 5, 5)
        for sid in (1, 2):
            self.db.add(Conversation(student_id=sid))
            self.db.add(Document(student_id=sid, file_name="Lecture.pdf",
                                 file_hash="a"*64, total_pages=1, total_chunks=1))
        self.db.commit()
        data = self.dashboard.get_dashboard(1)
        self.assertEqual(data["total_documents"], 1)
        self.assertEqual(data["total_conversations"], 1)
        self.assertEqual(data["quiz_statistics"]["accuracy"], 50.0)
        self.assertEqual(data["quiz_statistics"]["total_quizzes"], 2)
        self.assertEqual([q["topic"] for q in data["recent_quizzes"]], ["Topic 2", "Topic 1"])

    def test_recent_limit_does_not_limit_statistics(self):
        for day in range(6, 0, -1):
            self.add_quiz(1, day, 1, 2)
        self.db.commit()
        data = self.dashboard.get_dashboard(1)
        self.assertEqual(data["quiz_statistics"]["total_quizzes"], 6)
        self.assertEqual([q["topic"] for q in data["recent_quizzes"]],
                         [f"Topic {day}" for day in range(6, 1, -1)])


if __name__ == "__main__":
    main(verbosity=2)
