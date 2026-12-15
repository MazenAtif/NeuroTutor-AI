from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Student

from backend.app.repositories.base_repository import (
    BaseRepository
)


class StudentRepository(BaseRepository[Student]):

    def __init__(self, db: Session):

        super().__init__(
            db=db,
            model=Student
        )

    # ==========================================
    # Find By Name
    # ==========================================

    def get_by_name(
        self,
        name: str
    ) -> list[Student]:

        statement = (
            select(Student)
            .where(Student.name == name)
        )

        return list(
            self.db.scalars(statement).all()
        )

    # ==========================================
    # Search Students
    # ==========================================

    def search(
        self,
        keyword: str
    ) -> list[Student]:

        statement = (
            select(Student)
            .where(
                Student.name.icontains(
                    keyword,
                    autoescape=True
                )
            )
            .order_by(Student.name)
        )

        return list(
            self.db.scalars(statement).all()
        )