from enum import Enum

from pydantic import BaseModel, Field


class IntentType(str, Enum):

    EXPLAIN = "explain"
    SUMMARIZE = "summarize"
    QUIZ = "quiz"
    COMPARE = "compare"


class IntentResponse(BaseModel):

    intent: IntentType

    confidence: float = Field(
        ge=0,
        le=1
    )

    probabilities: dict[str, float]

    requires_fallback: bool


