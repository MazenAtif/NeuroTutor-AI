from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from ..quiz.graph import build_quiz_graph
from .nodes import TutorNodes, save_history
from .router import after_classifier, by_intent
from .state import TutorState
from .general import general_reply, is_general


def build_tutor_graph(settings, intent_service, rag, llm, checkpointer=None):
    nodes = TutorNodes(intent_service, rag, llm)
    graph = StateGraph(TutorState)
    graph.add_node("classify", nodes.classify)
    graph.add_node("fallback", nodes.fallback)
    graph.add_node("route", lambda state: {"intent": state["intent"]})
    graph.add_node("quiz", build_quiz_graph(rag, llm, settings))
    graph.add_node("save", save_history)
    async def greet(state):
        return await general_reply(state, llm)

    graph.add_node("general_chat", greet)
    graph.add_conditional_edges(
        START, lambda s: "general_chat" if is_general(s["question"]) else "classify",
        ["general_chat", "classify"],
    )
    graph.add_edge("general_chat", "save")
    graph.add_conditional_edges("classify", after_classifier,
                                {"fallback": "fallback", "route": "route"})
    graph.add_edge("fallback", "route")
    routes = {"quiz": "quiz"}
    for intent in ("explain", "summarize", "compare"):
        graph.add_node(intent, nodes.respond)
        routes[intent] = intent
        graph.add_edge(intent, "save")
    graph.add_conditional_edges("route", by_intent, routes)
    graph.add_edge("quiz", "save")
    graph.add_edge("save", END)
    return graph.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver())

