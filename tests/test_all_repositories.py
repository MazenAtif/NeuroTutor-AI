from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.database.base import Base
from backend.app.models import (
    Student, Conversation, Message, Document, QuizSession, QuizAnswer,
)
from backend.app.repositories import (
    StudentRepository, ConversationRepository, DocumentRepository, QuizRepository,
)


def test_all_repositories():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(conn)

    with Session(engine, autoflush=False) as db:
        students = StudentRepository(db)
        chats = ConversationRepository(db)
        docs = DocumentRepository(db)
        quizzes = QuizRepository(db)
        sid = students.create(Student(name="Ahmed")).id
        other = students.create(Student(name="Omar")).id
        chat = chats.create(Conversation(student_id=sid, title="CNN"))
        cid, thread = chat.id, chat.thread_id
        chats.add_message(Message(conversation_id=cid, role="user", content="Explain CNN"))
        chats.add_message(Message(
            conversation_id=cid, role="assistant", content="Convolutional Neural Network",
            intent="explain", confidence=0.99, sources=[{"page": 2}],
        ))
        digest = "a" * 64
        did = docs.create(Document(
            student_id=sid, file_name="Lecture1.pdf", file_hash=digest,
            total_pages=55, total_chunks=56,
        )).id
        quiz = quizzes.create(QuizSession(
            student_id=sid, document_id=did, topic="CNN", total_questions=2,
            score=0, status="in_progress",
        ))
        qid = quiz.id
        for number, selected in enumerate([0, 1], start=1):
            quizzes.add_answer(QuizAnswer(
                quiz_id=qid, question_number=number, question="Which model processes images?",
                options=["CNN", "RNN", "LSTM", "GRU"], selected_index=selected,
                correct_index=0, is_correct=selected == 0, difficulty="easy",
                explanation="CNNs learn spatial features.",
            ))
        quizzes.update(quiz, score=1, status="completed")
        quizzes.create(QuizSession(
            student_id=sid, topic="RNN", total_questions=5, score=0, status="in_progress",
        ))
        db.commit()
        db.expunge_all()

        assert students.get_by_id(sid).name == "Ahmed"
        assert len(chats.get_by_student(sid)) == 1
        assert len(chats.get_by_thread_id(thread, sid).messages) == 2
        messages = chats.get_messages(cid, sid)
        assert [m.role for m in messages] == ["user", "assistant"]
        assert messages[1].sources == [{"page": 2}]
        print("Students and conversations passed")

        assert docs.get_by_hash(sid, digest).id == did
        assert docs.exists(sid, digest)
        assert docs.get_student_hashes(sid) == [digest]
        assert len(docs.get_by_student(sid)) == 1
        print("Documents passed")

        assert len(quizzes.get_by_student(sid)) == 2
        assert len(quizzes.get_with_answers(qid, sid).answers) == 2
        assert [q.id for q in quizzes.get_completed_quizzes(sid)] == [qid]
        stats = quizzes.get_statistics(sid)
        assert stats == {
            "total_quizzes": 1, "total_questions": 2, "correct_answers": 1,
            "wrong_answers": 1, "accuracy": 50.0,
        }
        print("Quiz statistics passed", stats)

        assert chats.get_by_thread_id(thread, other) is None
        assert chats.get_messages(cid, other) == []
        assert not docs.exists(other, digest)
        assert docs.get_student_hashes(other) == []
        assert quizzes.get_with_answers(qid, other) is None
        assert quizzes.get_statistics(other)["accuracy"] == 0.0
        print("Student isolation passed")

    engine.dispose()
    print("All repository integration tests passed!")


if __name__ == "__main__":
    test_all_repositories()
