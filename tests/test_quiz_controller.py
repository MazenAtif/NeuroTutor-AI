import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.agents.tutor.graph import build_tutor_graph
from backend.app.controllers import ChatController, StudentController
from backend.app.core.config import get_settings
from backend.app.database.base import Base
from backend.app.models import Document
from backend.app.repositories import DocumentRepository


class QuizTests(IsolatedAsyncioTestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = Session(engine, expire_on_commit=False)
        self.addCleanup(db.close)
        self.db = db
        students = StudentController(db)
        self.sid = students.create_student("Ahmed").id
        self.other = students.create_student("Omar").id
        doc = DocumentRepository(db).create(Document(
            student_id=self.sid, file_name="Lecture1.pdf", file_hash="a"*64,
            total_pages=55, total_chunks=56,
        ))
        db.commit()
        classifier, rag, llm = AsyncMock(), AsyncMock(), AsyncMock()
        classifier.predict.return_value = SimpleNamespace(
            intent=SimpleNamespace(value="quiz"), confidence=0.99, requires_fallback=False
        )
        rag.retrieve.return_value = [
            SimpleNamespace(text="CNN and RNN", file_name=doc.file_name, page_number=2)
        ]
        llm.generate.side_effect = [
            json.dumps(dict(question=q, options=["CNN", "RNN", "C", "D"],
                            correct_index=i, explanation="Lecture example."))
            for i, q in enumerate(["Which model processes images?", "Which model uses recurrence?"])
        ]
        self.chat = ChatController(db, build_tutor_graph(get_settings(), classifier, rag, llm))
        self.quiz = self.chat.quizzes
        thread = self.chat.chats.create_conversation(self.sid).thread_id
        self.key = self.sid, thread, doc.id

    async def test_score_and_isolation(self):
        await self.chat.ask(*self.key, "Quiz me on networks", quiz_size=2)
        await self.chat.submit_choice(*self.key, 0)
        self.assertEqual(self.quiz.get_history(self.sid), [])
        result = await self.chat.submit_choice(*self.key, 0)
        self.db.expunge_all()
        quiz = self.quiz.get_quiz(self.sid, result["quiz_id"])
        self.assertEqual([a.is_correct for a in quiz.answers], [True, False])
        self.assertEqual(quiz.score, 1)
        self.assertEqual(quiz.percentage, 50)
        self.assertIsNotNone(quiz.completed_at)
        with self.assertRaises(ValueError):
            self.quiz.get_quiz(self.other, quiz.id)
        with self.assertRaises(ValueError):
            await self.chat.submit_choice(*self.key, 0)
        stats = self.quiz.get_statistics(self.sid)
        self.assertEqual(stats["total_quizzes"], 1)
        self.assertEqual(stats["accuracy"], 50)
        self.assertEqual(self.quiz.get_history(self.other), [])

    async def test_final_message_failure_rolls_back_quiz(self):
        await self.chat.ask(*self.key, "Quiz me", quiz_size=1)
        with patch.object(self.chat.chats.conversations, "add_message", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                await self.chat.submit_choice(*self.key, 0)
        self.assertEqual(self.quiz.get_history(self.sid), [])
        self.assertEqual(len(self.chat.chats.get_messages(*self.key[:2])), 2)


if __name__ == "__main__":
    main(verbosity=2)
