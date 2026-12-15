from typing import TypedDict


class QuizState(TypedDict, total=False):
    question: str
    document_id: str | None
    quiz_size: int
    difficulty: str
    history: list[dict]
    current: dict
    selected: int
    answer: str
    sources: list[dict]

