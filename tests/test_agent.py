"""Run from the project root with python -m tests.test_agent."""
import asyncio
import re
import time
from uuid import uuid4

from langgraph.types import Command
from backend.app.agents.tutor.graph import build_tutor_graph
from backend.app.core.config import get_settings
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.intent_service import IntentService
from backend.app.services.llm_service import LLMService
from backend.app.services.rag_service import RAGService
from backend.app.services.vector_store_service import VectorStoreService


def new_session():
    return {"configurable": {"thread_id": str(uuid4())}, "recursion_limit": 150}


def option_text(letter, option):
    return re.sub(rf"^\s*\(?{letter}[.)]\s+", "", option, count=1, flags=re.I)


def question_text(item):
    text = item["question"]
    # Remove an embedded option list only when all four labels are present.
    if re.findall(r"(?m)^\s*\(?([A-D])[.)]\s+", text) == list("ABCD"):
        text = re.split(r"(?m)^\s*\(?A[.)]\s+", text, maxsplit=1)[0]
    return text.strip()


def feedback(row):
    index = row["correct_index"]
    print("Correct!" if row["correct"] else "Incorrect.")
    letter = "ABCD"[index]
    print(f'Answer: {letter}. {option_text(letter, row["options"][index])}')
    print(row["explanation"])
    print(f'Source: {row["file_name"]} | Page {row["page_number"]}')


def read_choice(item):
    if item.get("feedback"):
        feedback(item["feedback"])
    print(f'\nQuestion {item["number"]}/{item["total"]} | {item["difficulty"]}')
    print(question_text(item))
    for letter, option in zip("ABCD", item["options"]):
        print(f"  {letter}. {option_text(letter, option)}")
    while True:
        choice = input("Your choice [A-D, /cancel, /exit]: ").strip().upper()
        if choice in ("/CANCEL", "/EXIT"):
            return choice
        if choice in ("A", "B", "C", "D"):
            return "ABCD".index(choice)
        print("Enter one letter from A to D.")


async def chat(graph, default_size):
    config = new_session()
    print("Ask in English. Example: Explain CNN to me")
    print("Quiz example: /quiz 2 deep learning | /reset | /exit")
    while True:
        text = input("\nYou: ").strip()
        if not text:
            continue
        if text.lower() in ("/exit", "exit", "quit"):
            return
        if text.lower() == "/reset":
            config = new_session()
            print("New session.")
            continue
        size = default_size
        if text.lower().startswith("/quiz"):
            parts = text.split(maxsplit=2)
            if len(parts) != 3 or not re.fullmatch(r"[0-9]{1,2}", parts[1]):
                print("Use /quiz 2 deep learning")
                continue
            size = int(parts[1])
            text = "Quiz me on " + parts[2]
        else:
            count = re.search(r"\b([0-9]+)\s+(?:questions?|mcqs?)\b", text, re.I)
            if count and len(count[1]) < 5:
                size = int(count[1])
        if not 1 <= size <= 30:
            print("Choose 1 to 30 questions.")
            continue
        request = {"question": text, "quiz_size": size, "document_id": None}
        try:
            first = True
            while True:
                start = time.perf_counter()
                result = await graph.ainvoke(request, config=config)
                print(f'Processing: {time.perf_counter()-start:.2f}s')
                if first:
                    print("Route:", result["intent"], "Confidence:", result["confidence"], "Fallback:", result["requires_fallback"])
                    first = False
                pending = result.get("__interrupt__")
                if not pending:
                    if result.get("history"):
                        feedback(result["history"][-1])
                    print("\nNeuroTutor:", result["answer"])
                    for i, src in enumerate(result.get("sources", []), 1):
                        print(f'[S{i}] {src["file_name"]} | Page {src["page_number"]}')
                    break
                choice = read_choice(pending[0].value)
                if choice == "/EXIT":
                    return
                if choice == "/CANCEL":
                    config = new_session()
                    print("Quiz canceled. New session.")
                    break
                request = Command(resume=choice)
        except (ValueError, RuntimeError) as exc:
            print(f"Request failed: {exc}. Starting a new session.")
            config = new_session()


async def main():
    settings = get_settings()
    llm = LLMService(settings)
    if not await llm.health_check():
        raise SystemExit(f"Check Ollama and {settings.LLM_MODEL} at {settings.OLLAMA_BASE_URL}")
    emb = EmbeddingService(settings)
    classifier = IntentService(settings, emb)
    store = VectorStoreService(settings)
    try:
        await store.initialize()
        count = await store.count()
        if not count:
            raise SystemExit("No lecture indexed. Run python -m tests.test_vector_store first.")
        rag = RAGService(settings, emb, store, llm)
        graph = build_tutor_graph(settings, classifier, rag, llm)
        print(f"NeuroTutor | {count} chunks | {settings.LLM_MODEL}")
        await chat(graph, settings.DEFAULT_QUIZ_SIZE)
    finally:
        await store.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (EOFError, KeyboardInterrupt):
        print("\nSession ended.")
