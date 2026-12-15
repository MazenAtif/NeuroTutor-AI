from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..controllers import ConversationController
from ..database.connection import get_db
from ..schemas.conversation_schema import (
    ConversationCreate, ConversationRename, ConversationResponse, MessageResponse,
)

router = APIRouter(prefix="/students/{student_id}/conversations", tags=["Conversations"])


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation(student_id: int, body: ConversationCreate, db: Session = Depends(get_db)):
    return ConversationController(db).create_conversation(student_id, body.title)


@router.get("", response_model=list[ConversationResponse])
def list_conversations(student_id: int, db: Session = Depends(get_db)):
    return ConversationController(db).get_conversations(student_id)


@router.get("/{thread_id}/messages", response_model=list[MessageResponse])
def get_messages(student_id: int, thread_id: str, db: Session = Depends(get_db)):
    return ConversationController(db).get_messages(student_id, thread_id)


@router.patch("/{thread_id}", response_model=ConversationResponse)
def rename_conversation(student_id: int, thread_id: str, body: ConversationRename,
                        db: Session = Depends(get_db)):
    return ConversationController(db).rename_conversation(student_id, thread_id, body.title)


@router.delete("/{thread_id}", status_code=204)
def delete_conversation(student_id: int, thread_id: str, db: Session = Depends(get_db)):
    ConversationController(db).delete_conversation(student_id, thread_id)
