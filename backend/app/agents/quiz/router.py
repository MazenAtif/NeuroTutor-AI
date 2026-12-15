from .state import QuizState


def after_grading(state: QuizState) -> str:
    return "finish" if len(state["history"]) >= state["quiz_size"] else "generate"

