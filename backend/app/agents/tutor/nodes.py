from backend.app.services.study_service import StudyService
import json
from langchain_core.messages import AIMessage, HumanMessage
from backend.app.schemas.intent_schema import IntentType
from .state import TutorState


class TutorNodes:
    def __init__(self, intent_service, rag, llm):
        self.classifier, self.rag, self.llm = intent_service, rag, llm

    async def classify(self, state: TutorState):
        text = state["question"].strip()
        if not text:
            raise ValueError("Question cannot be blank")
        result = await self.classifier.predict(text)
        return {"intent": result.intent.value, "confidence": result.confidence,
                "requires_fallback": result.requires_fallback,
                "messages": [HumanMessage(content=text)], "history": [],
                "answer": "", "sources": []}

    async def fallback(self, state: TutorState):
        raw = await self.llm.generate(
            prompt=state["question"], temperature=0, json_mode=True,
            system_prompt='Classify the request. Return only JSON {"intent":"explain"}. '
                          'Allowed values: explain, summarize, compare, quiz. '
                          'Use quiz for testing the student. Use explain for factual questions.')
        try:
            intent = IntentType(json.loads(raw)["intent"]).value
        except (ValueError, TypeError, KeyError):
            intent = state["intent"]
        return {"intent": intent}

    async def respond(self, state: TutorState):
        study = StudyService(self.rag, self.llm)
        if state["intent"] == "summarize":
            return await study.summarize(state["question"], state.get("document_id"))
        if state["intent"] == "compare":
            return await study.compare(state["question"], state.get("document_id"))
        result = await self.rag.answer(state["question"], state.get("document_id"))
        return {"answer": result.answer,
                "sources": [s.model_dump() for s in result.sources]}


def save_history(state: TutorState):
    return {"messages": [AIMessage(content=state["answer"])]}

