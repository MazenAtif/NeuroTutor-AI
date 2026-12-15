from pathlib import Path

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Document
from backend.app.repositories import DocumentRepository, StudentRepository
from backend.app.services.chunking_service import ChunkingService
from backend.app.services.document_service import DocumentService
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.vector_store_service import VectorStoreService


class DocumentController:
    """Register local PDFs using a shared, initialized vector store."""

    def __init__(self, db: Session, settings: Settings,
                 embeddings: EmbeddingService, store: VectorStoreService):
        self.db = db
        self.documents = DocumentRepository(db)
        self.students = StudentRepository(db)
        self.directory = settings.DOCUMENTS_DIR.resolve()
        self.extractor = DocumentService(settings)
        self.chunker = ChunkingService(settings)
        self.embeddings = embeddings
        self.store = store

    def get_documents(self, student_id: int) -> list[Document]:
        return self.documents.get_by_student(student_id)

    def get_document(self, student_id: int, document_id: int) -> Document:
        doc = self.documents.get_by_id(document_id)
        if doc is None or doc.student_id != student_id:
            raise ValueError("Document not found.")
        return doc

    async def index_document(self, student_id: int, file_path: str | Path) -> Document:
        path = (self.directory / file_path).resolve()
        if not path.is_relative_to(self.directory) or path.suffix.lower() != ".pdf":
            raise ValueError("Expected a PDF inside the documents directory.")
        if self.students.get_by_id(student_id) is None:
            raise ValueError("Student not found.")

        pdf = self.extractor.extract_pdf(path)
        digest = pdf.document_id
        chunks = self.chunker.chunk_document(pdf)
        if not chunks:
            raise ValueError("No usable text in this PDF.")

        # Vectors are shared by content hash. SQL ownership is per student.
        if not await self.store.document_exists(digest):
            vectors = await self.embeddings.embed_documents([c.text for c in chunks])
            await self.store.upsert_chunks(chunks, vectors)

        existing = self.documents.get_by_hash(student_id, digest)
        if existing is not None:
            return existing

        try:
            doc = self.documents.create(Document(
                student_id=student_id, file_hash=digest, file_name=pdf.file_name,
                total_pages=pdf.total_pages, total_chunks=len(chunks),
            ))
            self.db.commit()
            return doc
        except IntegrityError:
            self.db.rollback()
            # Another request may have registered the same file concurrently.
            existing = self.documents.get_by_hash(student_id, digest)
            if existing is None:
                raise
            return existing
        except Exception:
            self.db.rollback()
            raise
