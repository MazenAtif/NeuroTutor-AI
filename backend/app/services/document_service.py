import hashlib
import re

from pathlib import Path

import pymupdf

from backend.app.core.config import Settings

from backend.app.schemas.document_schema import (
    DocumentPage,
    ExtractedDocument
)


class DocumentService:

    def __init__(self, settings: Settings):

        self.settings = settings
        self.documents_dir = settings.DOCUMENTS_DIR

    def _generate_document_id(
        self,
        file_path: Path
    ) -> str:

        hasher = hashlib.sha256()

        with file_path.open("rb") as file:

            for block in iter(
                lambda: file.read(65536),
                b""
            ):

                hasher.update(block)

        return hasher.hexdigest()

    def _clean_text(self, text: str) -> str:

        # Remove null characters
        text = text.replace("\x00", "")

        # Normalize line endings
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # Remove repeated spaces
        text = re.sub(r"[ \t]+", " ", text)

        # Reduce excessive blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    def extract_pdf(
        self,
        file_path: Path
    ) -> ExtractedDocument:

        file_path = Path(file_path)

        if not file_path.is_file():

            raise FileNotFoundError(
                f"File not found: {file_path}"
            )

        if file_path.suffix.lower() != ".pdf":

            raise ValueError(
                "Only PDF files are supported."
            )

        document_id = self._generate_document_id(
            file_path
        )

        pages = []

        try:

            with pymupdf.open(file_path) as pdf:

                if not pdf.is_pdf:

                    raise ValueError(
                        "Invalid PDF format."
                    )

                if pdf.needs_pass:

                    raise ValueError(
                        "Password-protected PDF."
                    )

                total_pages = len(pdf)

                for page_number, page in enumerate(
                    pdf,
                    start=1
                ):

                    raw_text = page.get_text(
                        "text",
                        sort=False
                    )

                    cleaned_text = self._clean_text(
                        raw_text
                    )

                    if not cleaned_text:
                        continue

                    document_page = DocumentPage(
                        document_id=document_id,
                        file_name=file_path.name,
                        page_number=page_number,
                        text=cleaned_text
                    )

                    pages.append(document_page)

        except pymupdf.FileDataError as error:

            raise ValueError(
                "The PDF file is empty or corrupted."
            ) from error

        if not pages:

            raise ValueError(
                "No readable text found. "
                "This PDF may require OCR."
            )

        total_characters = sum(
            len(page.text)
            for page in pages
        )

        return ExtractedDocument(
            document_id=document_id,
            file_name=file_path.name,
            total_pages=total_pages,
            extracted_pages=len(pages),
            total_characters=total_characters,
            pages=pages
        )