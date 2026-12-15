from langgraph.graph import StateGraph, START, END
from .state import QuizState
from .nodes import QuizNodes, wait_for_answer, grade, finish
from .router import after_grading


def build_quiz_graph(rag, llm, settings):
    nodes = QuizNodes(rag, llm, settings)
    graph = StateGraph(QuizState)
    graph.add_node("setup", nodes.start)
    graph.add_node("generate", nodes.generate)
    graph.add_node("wait", wait_for_answer)
    graph.add_node("grade", grade)
    graph.add_node("finish", finish)
    graph.add_edge(START, "setup")
    graph.add_edge("setup", "generate")
    graph.add_edge("generate", "wait")
    graph.add_edge("wait", "grade")
    graph.add_conditional_edges("grade", after_grading,
                                {"generate": "generate", "finish": "finish"})
    graph.add_edge("finish", END)
    return graph.compile()

