from langgraph.types import Command
from sqlalchemy.orm import Session

from backend.app.agents.tutor.general import is_general
from backend.app.repositories import DocumentRepository
from .conversation_controller import ConversationController
from .quiz_controller import QuizController


class ChatController:
    """Use a request-scoped session and an application-scoped tutor graph."""

    def __init__(self, db: Session, graph):
        self.chats = ConversationController(db)
        self.documents = DocumentRepository(db)
        self.graph = graph
        self.quizzes = QuizController(db)

    def _context(self, student_id: int, thread_id: str, document_id: int | None):
        chat = self.chats.get_conversation(student_id, thread_id)
        if document_id is None:
            return {"configurable": {"thread_id": chat.thread_id}, "recursion_limit": 150}, None
        doc = self.documents.get_by_id(document_id)
        if doc is None or doc.student_id != student_id:
            raise ValueError("Document not found.")
        config = {"configurable": {"thread_id": chat.thread_id}, "recursion_limit": 150}
        return config, doc.file_hash

    async def ask(self, student_id: int, thread_id: str, document_id: int | None,
                  question: str, quiz_size: int = 5) -> dict:
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be blank.")
        if type(quiz_size) is not int or not 1 <= quiz_size <= 30:
            raise ValueError("Quiz size must be between 1 and 30.")
        config, digest = self._context(student_id, thread_id, document_id)
        state = await self.graph.aget_state(config)
        if any(task.interrupts for task in state.tasks):
            raise ValueError("Finish the pending quiz or start another conversation.")
        if digest is None and not is_general(question):
            raise ValueError("Upload and select a lecture PDF for study questions.")
        result = await self.graph.ainvoke(
            {"question": question, "document_id": digest, "quiz_size": quiz_size},
            config=config,
        )
        return self._save(student_id, thread_id, question, result)

    async def submit_choice(self, student_id: int, thread_id: str, document_id: int,
                            choice: int) -> dict:
        if type(choice) is not int or not 0 <= choice <= 3:
            raise ValueError("Choose an option from 0 to 3.")
        config, digest = self._context(student_id, thread_id, document_id)
        state = await self.graph.aget_state(config)
        if not any(task.interrupts for task in state.tasks):
            raise ValueError("No pending quiz in this conversation.")
        if state.values.get("document_id") != digest:
            raise ValueError("Select the original quiz document.")
        result = await self.graph.ainvoke(Command(resume=choice), config=config)
        quiz_id = None
        if not result.get("__interrupt__"):
            rows = result["history"]
            if len(rows) != state.values["quiz_size"]:
                raise ValueError("Incomplete quiz history.")
            # The final exchange commits the quiz and messages together.
            try:
                quiz = self.quizzes.stage_completed(
                    student_id, document_id, state.values["question"], rows
                )
                quiz_id = quiz.id
                response = self._save(student_id, thread_id, "ABCD"[choice], result)
            except Exception:
                self.chats.db.rollback()
                raise
        else:
            response = self._save(student_id, thread_id, "ABCD"[choice], result)
        response["quiz_id"] = quiz_id
        return response

    def _save(self, student_id, thread_id, text, result):
        pending = result.get("__interrupt__")
        quiz = None
        feedback = None
        if pending:
            item = pending[0].value
            quiz = {k: item[k] for k in ("number", "total", "difficulty", "question", "options")}
            feedback = item.get("feedback")
            answer = "\n".join([
                f"Question {quiz['number']}/{quiz['total']}: {quiz['question']}",
                *[f"{letter}. {opt}" for letter, opt in zip("ABCD", quiz["options"])],
            ])
        else:
            answer = result["answer"]
            if result.get("history"):
                feedback = result["history"][-1]

        sources = result.get("sources") or []
        self.chats.save_exchange(
            student_id, thread_id, text, answer, intent=result["intent"],
            confidence=result["confidence"], sources=sources,
        )
        return {
            "answer": answer, "intent": result["intent"], "sources": sources,
            "confidence": result["confidence"],
            "requires_fallback": result["requires_fallback"],
            "quiz": quiz, "feedback": feedback,
        }
