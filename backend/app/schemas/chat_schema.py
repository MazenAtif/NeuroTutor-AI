from typing import Literal
from pydantic import BaseModel, Field, PositiveInt

from .common_schema import Citation, RequestModel
from .intent_schema import IntentType
from .quiz_schema import PendingQuestion, QuizFeedback


class ChatRequest(RequestModel):
    document_id: PositiveInt | None = None
    question: str = Field(min_length=1)
    quiz_size: int | None = Field(default=None, ge=1, le=30)


class ChatResponse(BaseModel):
    answer: str
    intent: IntentType | Literal["general_chat"]
    confidence: float | None = Field(ge=0, le=1)
    requires_fallback: bool
    sources: list[Citation]
    quiz: PendingQuestion | None = None
    feedback: QuizFeedback | None = None
    quiz_id: PositiveInt | None = None
