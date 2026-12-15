from typing import Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from ..quiz.state import QuizState


class TutorState(QuizState, total=False):
    intent: str
    confidence: float
    requires_fallback: bool
    messages: Annotated[list[BaseMessage], add_messages]

