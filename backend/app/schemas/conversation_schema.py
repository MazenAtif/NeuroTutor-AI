from datetime import datetime
from typing import Literal

from pydantic import Field

from .common_schema import Citation, ORMResponse, RequestModel


class ConversationCreate(RequestModel):
    title: str = Field(default="New Conversation", min_length=1, max_length=200)


class ConversationRename(RequestModel):
    title: str = Field(min_length=1, max_length=200)


class ConversationResponse(ORMResponse):
    id: int
    student_id: int
    thread_id: str
    title: str
    created_at: datetime


class MessageResponse(ORMResponse):
    id: int
    role: Literal["user", "assistant"]
    content: str
    intent: str | None
    confidence: float | None
    sources: list[Citation]
    created_at: datetime
