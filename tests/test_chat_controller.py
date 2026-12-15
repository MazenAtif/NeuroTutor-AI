import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, Mock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.agents.tutor.graph import build_tutor_graph
from backend.app.controllers import ChatController, ConversationController, StudentController
from backend.app.core.config import get_settings
from backend.app.database.base import Base
from backend.app.models import Document
from backend.app.repositories import DocumentRepository


class ChatTests(IsolatedAsyncioTestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = Session(engine, expire_on_commit=False)
        self.addCleanup(db.close)
        students = StudentController(db)
        self.sid = students.create_student("Ahmed").id
        self.other = students.create_student("Omar").id
        self.chats = ConversationController(db)
        self.thread = self.chats.create_conversation(self.sid).thread_id
        self.doc = DocumentRepository(db).create(Document(
            student_id=self.sid, file_hash="a"*64, file_name="Lecture1.pdf",
            total_pages=55, total_chunks=56,
        ))
        db.commit()
        self.key = self.sid, self.thread, self.doc.id
        self.classifier = AsyncMock()
        self.rag = AsyncMock()
        self.llm = AsyncMock()
        self.graph = build_tutor_graph(get_settings(), self.classifier, self.rag, self.llm)
        self.ctrl = ChatController(db, self.graph)
        self.route("explain")

    def route(self, intent):
        self.classifier.predict.return_value = SimpleNamespace(
            intent=SimpleNamespace(value=intent), confidence=0.95, requires_fallback=False
        )

    async def test_answer_and_sources(self):
        source = Mock()
        source.model_dump.return_value = {"file_name": "Lecture1.pdf", "page_number": 2}
        self.rag.answer.return_value = SimpleNamespace(answer="A neural network.", sources=[source])
        response = await self.ctrl.ask(*self.key, "What is a CNN?")
        self.rag.answer.assert_awaited_once_with("What is a CNN?", self.doc.file_hash)
        messages = self.chats.get_messages(self.sid, self.thread)
        self.assertEqual([m.role for m in messages], ["user", "assistant"])
        self.assertEqual(messages[1].sources[0]["page_number"], 2)
        self.assertEqual(messages[1].content, response["answer"])
        self.assertIsNone(response["quiz"])

    async def test_ownership(self):
        with self.assertRaises(ValueError):
            await self.ctrl.ask(self.other, self.thread, self.doc.id, "Explain CNN")
        other_thread = self.chats.create_conversation(self.other).thread_id
        with self.assertRaises(ValueError):
            await self.ctrl.ask(self.other, other_thread, self.doc.id, "Explain CNN")
        self.classifier.predict.assert_not_awaited()

    async def test_quiz_resume(self):
        self.route("quiz")
        self.rag.retrieve.return_value = [
            SimpleNamespace(text="CNNs process images.", file_name="Lecture1.pdf", page_number=2)
        ]
        self.llm.generate.return_value = json.dumps({
            "question": "Which model processes images?", "options": ["CNN", "B", "C", "D"],
            "correct_index": 0, "explanation": "CNNs process images.",
        })
        start = await self.ctrl.ask(*self.key, "Quiz me on CNN", quiz_size=1)
        self.assertNotIn("correct_index", start["quiz"])
        with self.assertRaises(ValueError):
            await self.ctrl.ask(*self.key, "Explain CNN")
        with self.assertRaises(ValueError):
            await self.ctrl.submit_choice(*self.key, 4)
        end = await self.ctrl.submit_choice(*self.key, 0)
        self.assertIsNone(end["quiz"])
        self.assertTrue(end["feedback"]["correct"])
        self.assertIn("1/1", end["answer"])
        self.assertEqual(len(self.chats.get_messages(self.sid, self.thread)), 4)
        with self.assertRaises(ValueError):
            await self.ctrl.submit_choice(*self.key, 0)

    async def test_failed_generation(self):
        self.rag.answer.side_effect = RuntimeError("Simulated error")
        with self.assertRaises(RuntimeError):
            await self.ctrl.ask(*self.key, "Explain CNN")
        self.assertEqual(self.chats.get_messages(self.sid, self.thread), [])


if __name__ == "__main__":
    main(verbosity=2)
