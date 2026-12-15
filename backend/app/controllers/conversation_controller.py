from sqlalchemy.orm import Session

from backend.app.models import Conversation, Message
from backend.app.repositories import ConversationRepository, StudentRepository


class ConversationController:
    def __init__(self, db: Session):
        self.db = db
        self.conversations = ConversationRepository(db)
        self.students = StudentRepository(db)

    @staticmethod
    def _validate_title(title: str) -> str:
        title = title.strip()
        if not 1 <= len(title) <= 200:
            raise ValueError("Title must contain 1 to 200 characters.")
        return title

    def create_conversation(
        self, student_id: int, title: str = "New Conversation"
    ) -> Conversation:
        title = self._validate_title(title)
        try:
            if self.students.get_by_id(student_id) is None:
                raise ValueError("Student not found.")
            chat = self.conversations.create(Conversation(student_id=student_id, title=title))
            self.db.commit()
            return chat
        except Exception:
            self.db.rollback()
            raise

    def get_conversations(self, student_id: int) -> list[Conversation]:
        return self.conversations.get_by_student(student_id)

    def get_conversation(self, student_id: int, thread_id: str) -> Conversation:
        chat = self.conversations.get_by_thread_id(thread_id, student_id)
        if chat is None:
            raise ValueError("Conversation not found.")
        return chat

    def get_messages(self, student_id: int, thread_id: str) -> list[Message]:
        return list(self.get_conversation(student_id, thread_id).messages)

    def rename_conversation(self, student_id: int, thread_id: str, title: str) -> Conversation:
        title = self._validate_title(title)
        try:
            chat = self.get_conversation(student_id, thread_id)
            self.conversations.update(chat, title=title)
            self.db.commit()
            return chat
        except Exception:
            self.db.rollback()
            raise

    def save_exchange(
        self, student_id: int, thread_id: str, question: str, answer: str, *,
        intent: str | None = None, confidence: float | None = None,
        sources: list[dict] | None = None,
    ) -> tuple[Message, Message]:
        """Persist both messages together after the agent has responded."""
        if not question.strip() or not answer.strip():
            raise ValueError("Both messages must contain text.")
        if confidence is not None and not 0 <= confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1.")
        try:
            chat = self.get_conversation(student_id, thread_id)
            user = self.conversations.add_message(Message(
                conversation=chat, role="user", content=question.strip()
            ))
            assistant = self.conversations.add_message(Message(
                conversation=chat, role="assistant", content=answer.strip(),
                intent=intent, confidence=confidence, sources=sources or [],
            ))
            self.db.commit()
            return user, assistant
        except Exception:
            self.db.rollback()
            raise

    def delete_conversation(self, student_id: int, thread_id: str) -> None:
        try:
            self.conversations.delete(self.get_conversation(student_id, thread_id))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
