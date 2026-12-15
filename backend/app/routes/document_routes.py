from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from ..controllers import DocumentController
from ..database.connection import get_db
from ..repositories import DocumentRepository
from ..schemas.document_schema import DocumentResponse

router = APIRouter(prefix="/students/{student_id}/documents", tags=["Documents"])


@router.get("", response_model=list[DocumentResponse])
def list_documents(student_id: int, db: Session = Depends(get_db)):
    return DocumentRepository(db).get_by_student(student_id)


@router.post("", response_model=DocumentResponse)
async def upload_pdf(student_id: int, file: UploadFile, request: Request,
                     db: Session = Depends(get_db)):
    name = file.filename or ""
    if (not name.lower().endswith(".pdf") or len(name) > 200
            or any(c in name for c in '<>:"/\\|?*') or not name.isprintable()
            or Path(name).is_reserved()):
        raise HTTPException(400, "Use a valid PDF filename.")
    state = request.app.state
    controller = DocumentController(db, state.settings, state.embeddings, state.store)
    with TemporaryDirectory(dir=state.settings.DOCUMENTS_DIR) as folder:
        path = Path(folder) / name
        with path.open("xb") as target:
            while block := await file.read(1024 * 1024):
                if target.tell() + len(block) > 32 * 1024 * 1024:
                    raise HTTPException(413, "PDF exceeds 32 MiB.")
                target.write(block)
        async with state.index_lock:
            return await controller.index_document(student_id, path)
