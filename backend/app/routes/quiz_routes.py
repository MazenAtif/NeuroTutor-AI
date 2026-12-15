from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..controllers import QuizController
from ..database.connection import get_db
from ..schemas.quiz_schema import QuizDetail, QuizStatistics, QuizSummary

router = APIRouter(prefix="/students/{student_id}/quizzes", tags=["Quizzes"])


@router.get("", response_model=list[QuizSummary])
def quiz_history(student_id: int, db: Session = Depends(get_db)):
    return QuizController(db).get_history(student_id)


@router.get("/statistics", response_model=QuizStatistics)
def quiz_statistics(student_id: int, db: Session = Depends(get_db)):
    return QuizController(db).get_statistics(student_id)


@router.get("/{quiz_id}", response_model=QuizDetail)
def quiz_detail(student_id: int, quiz_id: int, db: Session = Depends(get_db)):
    return QuizController(db).get_quiz(student_id, quiz_id)
