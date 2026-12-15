from contextlib import asynccontextmanager
from unittest import TestCase, main
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base
from backend.app.database.connection import get_db
from backend.app.main import create_app
from backend.app.models import Document


@asynccontextmanager
async def fake_runtime(app):
    graph = AsyncMock()
    graph.aget_state.return_value.tasks = ()
    graph.ainvoke.return_value = dict(
        intent="explain", answer="CNNs process images.", confidence=0.96,
        requires_fallback=False, sources=[], history=[],
    )
    app.state.graph = graph
    app.state.store = AsyncMock()
    app.state.embeddings = AsyncMock()
    yield


class RouteTests(TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)

        def session():
            with Session(engine, expire_on_commit=False) as db:
                yield db

        self.app = create_app(fake_runtime)
        self.app.dependency_overrides[get_db] = session
        self.client = self.enterContext(TestClient(self.app))
        self.base = "/api/v1/students"
        student = self.client.post(self.base, json={"name": "Ahmed"})
        self.assertEqual(student.status_code, 201, student.text)
        self.url = self.base + "/" + str(student.json()["id"])

    def test_swagger_and_health(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertIn(self.base, self.client.get("/openapi.json").json()["paths"])

    def test_dashboard_and_quizzes(self):
        self.assertEqual(self.client.get(self.url + "/dashboard").json()["student_name"], "Ahmed")
        self.assertEqual(self.client.get(self.url + "/quizzes").json(), [])
        self.assertEqual(self.client.get(self.url + "/quizzes/statistics").json()["accuracy"], 0)
        self.assertEqual(self.client.get(self.url + "/quizzes/99").status_code, 404)

    def test_validation(self):
        self.assertEqual(self.client.post(self.base, json={"name": " "}).status_code, 422)
        response = self.client.post(self.url + "/documents", files={"file": ("bad.txt", b"x")})
        self.assertEqual(response.status_code, 400)

    def test_upload_chat_and_history(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import pymupdf

        with TemporaryDirectory() as folder, pymupdf.open() as pdf:
            pdf.new_page().insert_text((72, 72), "CNNs process images. " * 4)
            from backend.app.core.config import Settings
            from unittest.mock import PropertyMock
            self.app.state.store.document_exists.return_value = True
            with patch.object(Settings, "DOCUMENTS_DIR", new_callable=PropertyMock,
                              return_value=Path(folder)):
                uploaded = self.client.post(self.url + "/documents",
                                            files={"file": ("Lecture.pdf", pdf.tobytes())})
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        chats = self.url + "/conversations"
        thread = self.client.post(chats, json={}).json()["thread_id"]
        url = chats + "/" + thread
        body = {"document_id": uploaded.json()["id"], "question": "Explain CNN"}
        reply = self.client.post(url + "/ask", json=body)
        self.assertEqual(reply.status_code, 200, reply.text)
        self.assertEqual(len(self.client.get(url + "/messages").json()), 2)
        self.assertEqual(self.client.post(url + "/choice", json={
            "document_id": body["document_id"], "choice": 4,
        }).status_code, 422)


if __name__ == "__main__":
    main(verbosity=2)
