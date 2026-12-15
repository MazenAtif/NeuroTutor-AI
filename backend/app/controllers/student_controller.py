from sqlalchemy.orm import Session

from backend.app.models import Student
from backend.app.repositories import StudentRepository


class StudentController:
    def __init__(self, db: Session):
        self.db = db
        self.student_repository = StudentRepository(db)

    @staticmethod
    def _validate_name(name: str) -> str:
        name = name.strip()
        if not 1 <= len(name) <= 100:
            raise ValueError("Student name must contain 1 to 100 characters.")
        return name

    def create_student(self, name: str) -> Student:
        name = self._validate_name(name)
        try:
            student = self.student_repository.create(Student(name=name))
            self.db.commit()
            return student
        except Exception:
            self.db.rollback()
            raise

    def get_student(self, student_id: int) -> Student:
        student = self.student_repository.get_by_id(student_id)
        if student is None:
            raise ValueError("Student not found.")
        return student

    def get_all_students(self, skip: int = 0, limit: int = 100) -> list[Student]:
        return self.student_repository.get_all(skip=skip, limit=limit)

    def update_student(self, student_id: int, name: str) -> Student:
        name = self._validate_name(name)
        try:
            student = self.get_student(student_id)
            self.student_repository.update(student, name=name)
            self.db.commit()
            return student
        except Exception:
            self.db.rollback()
            raise

    def delete_student(self, student_id: int) -> None:
        """Delete SQL records only. Shared vector data is managed separately."""
        try:
            self.student_repository.delete(self.get_student(student_id))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
