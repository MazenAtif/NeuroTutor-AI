from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import Document
from .base_repository import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: Session):
        super().__init__(db, Document)

    def get_by_student(self, student_id: int) -> list[Document]:
        statement = (
            select(Document)
            .where(Document.student_id == student_id)
            .order_by(Document.id.desc())
        )
        return list(self.db.scalars(statement))

    def get_by_hash(self, student_id: int, file_hash: str) -> Document | None:
        return self.db.scalar(select(Document).where(
            Document.student_id == student_id, Document.file_hash == file_hash
        ))

    def exists(self, student_id: int, file_hash: str) -> bool:
        return self.get_by_hash(student_id, file_hash) is not None

    def get_student_hashes(self, student_id: int) -> list[str]:
        statement = select(Document.file_hash).where(
            Document.student_id == student_id
        ).order_by(Document.id)
        return list(self.db.scalars(statement))
