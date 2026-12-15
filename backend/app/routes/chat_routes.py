from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..controllers import ChatController
from ..database.connection import get_db
from ..schemas.chat_schema import ChatRequest, ChatResponse
from ..schemas.quiz_schema import QuizChoice

router = APIRouter(prefix="/students/{student_id}/conversations/{thread_id}", tags=["Chat"])


@router.post("/ask", response_model=ChatResponse)
async def ask(student_id: int, thread_id: str, body: ChatRequest, request: Request,
              db: Session = Depends(get_db)):
    state = request.app.state
    async with state.graph_lock:
        return await ChatController(db, state.graph).ask(
            student_id, thread_id, body.document_id, body.question,
            body.quiz_size or state.settings.DEFAULT_QUIZ_SIZE,
        )


@router.post("/choice", response_model=ChatResponse)
async def submit_choice(student_id: int, thread_id: str, body: QuizChoice, request: Request,
                        db: Session = Depends(get_db)):
    state = request.app.state
    async with state.graph_lock:
        return await ChatController(db, state.graph).submit_choice(
            student_id, thread_id, body.document_id, body.choice,
        )
