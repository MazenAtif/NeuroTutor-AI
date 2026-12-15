from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.models import Conversation, Message
from .base_repository import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    def __init__(self, db: Session):
        super().__init__(db, Conversation)

    def get_by_student(self, student_id: int) -> list[Conversation]:
        statement = (
            select(Conversation)
            .where(Conversation.student_id == student_id)
            .order_by(Conversation.id.desc())
        )
        return list(self.db.scalars(statement))

    def get_by_thread_id(self, thread_id: str, student_id: int) -> Conversation | None:
        statement = (
            select(Conversation)
            .where(Conversation.thread_id == thread_id, Conversation.student_id == student_id)
            .options(selectinload(Conversation.messages))
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(statement)

    def add_message(self, message: Message) -> Message:
        self.db.add(message)
        self.db.flush()
        return message

    def get_messages(self, conversation_id: int, student_id: int) -> list[Message]:
        statement = (
            select(Message)
            .join(Conversation)
            .where(Conversation.id == conversation_id, Conversation.student_id == student_id)
            .order_by(Message.id)
        )
        return list(self.db.scalars(statement))
