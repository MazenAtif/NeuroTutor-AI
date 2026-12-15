from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PositiveInt

from .common_schema import ORMResponse, RequestModel

Choice = Annotated[int, Field(ge=0, le=3)]
Options = Annotated[list[str], Field(min_length=4, max_length=4)]
Difficulty = Literal["easy", "medium", "hard"]


class QuizChoice(RequestModel):
    document_id: PositiveInt
    choice: Choice


class PendingQuestion(BaseModel):
    number: PositiveInt
    total: PositiveInt
    difficulty: Difficulty
    question: str
    options: Options


class QuizFeedback(BaseModel):
    selected: Choice
    correct_index: Choice
    correct: bool
    explanation: str
    file_name: str
    page_number: PositiveInt


class QuizAnswerResponse(ORMResponse):
    question_number: int
    question: str
    options: Options
    selected_index: Choice
    correct_index: Choice
    is_correct: bool
    difficulty: Difficulty
    explanation: str
    file_name: str | None
    page_number: int | None


class QuizSummary(ORMResponse):
    id: int
    document_id: int | None
    topic: str
    total_questions: int
    score: int
    percentage: float
    status: str
    completed_at: datetime | None


class QuizDetail(QuizSummary):
    answers: list[QuizAnswerResponse]


class QuizStatistics(BaseModel):
    total_quizzes: int
    total_questions: int
    correct_answers: int
    wrong_answers: int
    accuracy: float = Field(ge=0, le=100)
