from unittest import TestCase, main
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.controllers import ConversationController, StudentController
from backend.app.database.base import Base
from backend.app.models import Message


class ControllerTests(TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            Base.metadata.create_all(conn)
        self.db = Session(engine, autoflush=False, expire_on_commit=False)
        self.addCleanup(self.db.close)
        self.students = StudentController(self.db)
        self.chats = ConversationController(self.db)
        self.sid = self.students.create_student(" Ahmed ").id
        self.thread = self.chats.create_conversation(self.sid).thread_id

    def test_students(self):
        self.assertEqual(self.students.get_student(self.sid).name, "Ahmed")
        self.students.update_student(self.sid, "Ahmed Ali")
        self.assertEqual(self.students.get_all_students()[0].name, "Ahmed Ali")
        with self.assertRaises(ValueError):
            self.students.create_student("   ")
        self.students.delete_student(self.sid)
        self.db.expunge_all()
        self.assertEqual(self.chats.get_conversations(self.sid), [])
        with self.assertRaises(ValueError):
            self.chats.create_conversation(self.sid)

    def test_history(self):
        key = self.sid, self.thread
        self.chats.rename_conversation(*key, "CNN")
        user, _ = self.chats.save_exchange(
            *key, "Explain CNN", "Convolutional Neural Network",
            intent="explain", confidence=0.96, sources=[{"page": 2}],
        )
        message_id = user.id
        self.db.expunge_all()
        self.assertEqual(self.chats.get_conversation(*key).title, "CNN")
        messages = self.chats.get_messages(*key)
        self.assertEqual([m.role for m in messages], ["user", "assistant"])
        self.assertEqual(messages[1].sources, [{"page": 2}])
        self.chats.delete_conversation(*key)
        self.db.expunge_all()
        self.assertIsNone(self.db.get(Message, message_id))

    def test_student_isolation(self):
        other = self.students.create_student("Omar").id
        self.assertEqual(self.chats.get_conversations(other), [])
        with self.assertRaises(ValueError):
            self.chats.get_messages(other, self.thread)
        with self.assertRaises(ValueError):
            self.chats.save_exchange(other, self.thread, "Question", "Answer")
        with self.assertRaises(ValueError):
            self.chats.delete_conversation(other, self.thread)
        self.assertEqual(self.chats.get_messages(self.sid, self.thread), [])

    def test_rollback_on_second_message(self):
        repo = self.chats.conversations
        original = repo.add_message

        def fail_on_reply(message):
            if message.role == "assistant":
                raise RuntimeError("Simulated failure")
            return original(message)

        with patch.object(repo, "add_message", side_effect=fail_on_reply):
            with self.assertRaises(RuntimeError):
                self.chats.save_exchange(self.sid, self.thread, "Question", "Answer")
        self.db.expunge_all()
        self.assertEqual(self.chats.get_messages(self.sid, self.thread), [])


if __name__ == "__main__":
    main(verbosity=2)
