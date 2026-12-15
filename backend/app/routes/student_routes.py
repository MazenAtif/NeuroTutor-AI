from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..controllers import StudentController
from ..database.connection import get_db
from ..schemas.student_schema import StudentCreate, StudentUpdate, StudentResponse

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("", response_model=StudentResponse, status_code=201)
def create_student(body: StudentCreate, db: Session = Depends(get_db)):
    return StudentController(db).create_student(body.name)


@router.get("", response_model=list[StudentResponse])
def list_students(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
                  db: Session = Depends(get_db)):
    return StudentController(db).get_all_students(skip, limit)


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return StudentController(db).get_student(student_id)


@router.patch("/{student_id}", response_model=StudentResponse)
def rename_student(student_id: int, body: StudentUpdate, db: Session = Depends(get_db)):
    return StudentController(db).update_student(student_id, body.name)


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    StudentController(db).delete_student(student_id)
