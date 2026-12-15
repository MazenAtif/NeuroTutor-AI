from datetime import datetime, timezone

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from backend.app.database.base import Base

from backend.app.models import (
    Student,
    Conversation,
    Message,
    Document,
    QuizSession,
    QuizAnswer
)


# ==========================================
# Temporary Database
# ==========================================

engine = create_engine("sqlite:///:memory:")


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, record):

    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestSession = sessionmaker(
    bind=engine,
    expire_on_commit=False
)


def main():

    Base.metadata.create_all(bind=engine)

    print("=" * 60)
    print("NeuroTutor Database Relationships Test")
    print("=" * 60)

    with TestSession() as db:

        # ==========================================
        # Test 1 — Create Student
        # ==========================================

        student = Student(
            name="Ahmed"
        )

        db.add(student)
        db.flush()

        print("\nStudent Created")
        print("ID:", student.id)
        print("Name:", student.name)

        # ==========================================
        # Test 2 — Create Conversation
        # ==========================================

        conversation = Conversation(
            title="Understanding CNN",
            student=student
        )

        db.add(conversation)
        db.flush()

        print("\nConversation Created")
        print("ID:", conversation.id)
        print("Thread ID:", conversation.thread_id)

        # ==========================================
        # Test 3 — Create Messages
        # ==========================================

        user_message = Message(
            conversation=conversation,
            role="user",
            content="Explain CNN",
            intent="explain",
            confidence=0.99
        )

        ai_message = Message(
            conversation=conversation,
            role="assistant",
            content="CNN is a convolutional neural network.",
            sources=[
                {
                    "file_name": "Lecture1.pdf",
                    "page_number": 14
                }
            ]
        )

        db.add_all([
            user_message,
            ai_message
        ])

        db.flush()

        print("\nMessages Created")

        # ==========================================
        # Test 4 — Create Document
        # ==========================================

        document = Document(
            student=student,
            file_name="Lecture1.pdf",
            file_hash="a" * 64,
            total_pages=55,
            total_chunks=56
        )

        db.add(document)
        db.flush()

        print("\nDocument Created")
        print("Document ID:", document.id)

        # ==========================================
        # Test 5 — Create Quiz
        # ==========================================

        quiz = QuizSession(
            student=student,
            document=document,
            topic="CNN",
            total_questions=2,
            score=1,
            status="completed",
            completed_at=datetime.now(timezone.utc)
        )

        db.add(quiz)
        db.flush()

        print("\nQuiz Created")
        print("Quiz ID:", quiz.id)

        # ==========================================
        # Test 6 — Create Answers
        # ==========================================

        answer_1 = QuizAnswer(
            quiz_session=quiz,
            question_number=1,
            question="What does CNN stand for?",
            options=[
                "Convolutional Neural Network",
                "Central Neural Network",
                "Computer Neural Network",
                "Connected Neural Network"
            ],
            selected_index=0,
            correct_index=0,
            is_correct=True,
            difficulty="medium",
            explanation="CNN means Convolutional Neural Network."
        )

        answer_2 = QuizAnswer(
            quiz_session=quiz,
            question_number=2,
            question="Which operation reduces spatial dimensions?",
            options=[
                "Softmax",
                "Pooling",
                "ReLU",
                "Backpropagation"
            ],
            selected_index=0,
            correct_index=1,
            is_correct=False,
            difficulty="hard",
            explanation="Pooling reduces spatial dimensions."
        )

        db.add_all([answer_1, answer_2])

        db.commit()

        student_id = student.id
        document_id = document.id
        quiz_id = quiz.id

        print("\nAll records committed successfully!")

    # ==========================================
    # Test 7 — Read Relationships
    # ==========================================

    with TestSession() as db:

        student = db.get(Student, student_id)

        assert student is not None

        print("\n" + "=" * 60)
        print("Testing Relationships")
        print("=" * 60)

        print("\nStudent:", student.name)

        print("Conversations:", len(student.conversations))
        print("Documents:", len(student.documents))
        print("Quizzes:", len(student.quiz_sessions))

        assert len(student.conversations) == 1
        assert len(student.documents) == 1
        assert len(student.quiz_sessions) == 1

        conversation = student.conversations[0]

        assert conversation.student.id == student_id
        assert len(conversation.messages) == 2

        print("\nConversation:", conversation.title)

        for message in conversation.messages:

            print(
                f"{message.role}: {message.content}"
            )

        quiz = student.quiz_sessions[0]

        assert quiz.document.id == document_id
        assert len(quiz.answers) == 2
        assert quiz.percentage == 50.0

        print("\nQuiz Topic:", quiz.topic)
        print("Score:", quiz.score)
        print("Percentage:", quiz.percentage)
        print("Answers:", len(quiz.answers))

        for answer in quiz.answers:

            print(
                f"Question {answer.question_number}: "
                f"{answer.is_correct}"
            )

    # ==========================================
    # Test 8 — SET NULL
    # ==========================================

    with TestSession() as db:

        document = db.get(Document, document_id)

        db.delete(document)
        db.commit()

    with TestSession() as db:

        quiz = db.get(QuizSession, quiz_id)

        assert quiz is not None
        assert quiz.document_id is None

        print("\nSET NULL test passed!")

    # ==========================================
    # Test 9 — Cascade Delete
    # ==========================================

    with TestSession() as db:

        student = db.get(Student, student_id)

        db.delete(student)
        db.commit()

    with TestSession() as db:

        for model in [
            Student,
            Conversation,
            Message,
            Document,
            QuizSession,
            QuizAnswer
        ]:

            assert db.scalar(select(model)) is None

        print("Cascade delete test passed!")

    engine.dispose()

    print("\n" + "=" * 60)
    print("All relationship tests passed!")


if __name__ == "__main__":
    main()