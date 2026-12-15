from .state import TutorState


def after_classifier(state: TutorState) -> str:
    return "fallback" if state["requires_fallback"] else "route"


def by_intent(state: TutorState) -> str:
    return state["intent"]

