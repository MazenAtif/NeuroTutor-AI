from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database.base import Base

from backend.app.models import Student

from backend.app.repositories.student_repository import (
    StudentRepository
)


engine = create_engine("sqlite:///:memory:")

TestSession = sessionmaker(
    bind=engine,
    expire_on_commit=False
)


def main():

    Base.metadata.create_all(bind=engine)

    print("=" * 60)
    print("NeuroTutor Repository Test")
    print("=" * 60)

    with TestSession() as db:

        repo = StudentRepository(db)

        # Test Create

        student_1 = repo.create(
            Student(name="Ahmed")
        )

        student_2 = repo.create(
            Student(name="Omar")
        )

        student_3 = repo.create(
            Student(name="Mohamed")
        )

        db.commit()

        print("\nCreate Test Passed")

        # Test Count

        assert repo.count() == 3

        print("Count:", repo.count())

        # Test Get By ID

        student = repo.get_by_id(student_1.id)

        assert student is not None
        assert student.name == "Ahmed"

        print("Get By ID:", student.name)

        # Test Get All

        students = repo.get_all()

        assert len(students) == 3

        print("\nAll Students:")

        for student in students:

            print(student.id, student.name)

        # Test Search

        results = repo.search("ah")

        assert any(
            student.name == "Ahmed"
            for student in results
        )

        print("\nSearch Results:")

        for student in results:

            print(student.name)

        # Test Update

        repo.update(
            student_1,
            name="Ahmed Ali"
        )

        db.commit()

        assert student_1.name == "Ahmed Ali"

        print("\nUpdated Name:", student_1.name)

        # Test Pagination

        page = repo.get_all(
            skip=0,
            limit=2
        )

        assert len(page) == 2

        print("Pagination Test Passed")

        # Test Delete

        repo.delete(student_2)

        db.commit()

        assert repo.count() == 2

        print("Delete Test Passed")

        # Test Rollback

        repo.create(
            Student(name="Temporary Student")
        )

        assert repo.count() == 3

        db.rollback()

        assert repo.count() == 2

        print("Rollback Test Passed")

    engine.dispose()

    print("\nAll repository tests passed!")


if __name__ == "__main__":
    main()