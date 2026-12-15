from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock

import numpy as np
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.controllers import DocumentController, StudentController
from backend.app.core.config import get_settings
from backend.app.database.base import Base


class DocumentTests(IsolatedAsyncioTestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        db = Session(engine, expire_on_commit=False)
        self.addCleanup(db.close)
        students = StudentController(db)
        self.sid = students.create_student("Ahmed").id
        self.other = students.create_student("Omar").id
        self.store = AsyncMock()
        self.store.document_exists.return_value = False
        self.emb = AsyncMock()
        self.emb.embed_documents.side_effect = lambda texts: np.zeros((len(texts), 384))
        self.ctrl = DocumentController(db, get_settings(), self.emb, self.store)

    async def test_index_and_reuse(self):
        doc = await self.ctrl.index_document(self.sid, "Lecture1.pdf")
        self.assertGreater(doc.total_pages, 0)
        self.assertGreater(doc.total_chunks, 0)
        chunks, vectors = self.store.upsert_chunks.await_args.args
        self.assertEqual(len(chunks), doc.total_chunks)
        self.assertEqual(vectors.shape, (doc.total_chunks, 384))
        self.store.document_exists.return_value = True
        again = await self.ctrl.index_document(self.sid, "Lecture1.pdf")
        self.assertEqual(doc.id, again.id)
        self.assertEqual(len(self.ctrl.get_documents(self.sid)), 1)
        with self.assertRaises(ValueError):
            self.ctrl.get_document(self.other, doc.id)
        shared = await self.ctrl.index_document(self.other, "Lecture1.pdf")
        self.assertNotEqual(shared.id, doc.id)
        self.assertEqual(shared.file_hash, doc.file_hash)
        self.emb.embed_documents.assert_awaited_once()
        self.store.upsert_chunks.assert_awaited_once()

    async def test_existing_vectors_without_sql_record(self):
        self.store.document_exists.return_value = True
        doc = await self.ctrl.index_document(self.sid, "Lecture1.pdf")
        self.assertEqual(self.ctrl.get_document(self.sid, doc.id).file_name, "Lecture1.pdf")
        self.emb.embed_documents.assert_not_awaited()
        self.store.upsert_chunks.assert_not_awaited()

    async def test_failed_index(self):
        self.store.upsert_chunks.side_effect = RuntimeError("Simulated failure")
        with self.assertRaises(RuntimeError):
            await self.ctrl.index_document(self.sid, "Lecture1.pdf")
        self.assertEqual(self.ctrl.get_documents(self.sid), [])

    async def test_invalid_requests(self):
        with self.assertRaises(ValueError):
            await self.ctrl.index_document(self.sid, "../outside.pdf")
        with self.assertRaises(ValueError):
            await self.ctrl.index_document(-1, "Lecture1.pdf")
        self.store.document_exists.assert_not_awaited()


if __name__ == "__main__":
    main(verbosity=2)
