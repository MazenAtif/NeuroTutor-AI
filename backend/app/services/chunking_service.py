from uuid import uuid5, NAMESPACE_URL

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from backend.app.core.config import Settings

from backend.app.schemas.document_schema import (
    ExtractedDocument,
    DocumentChunk
)


class ChunkingService:

    def __init__(self, settings: Settings):

        self.settings = settings

        self.chunk_size = settings.CHUNK_SIZE

        self.chunk_overlap = settings.CHUNK_OVERLAP

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=[
                "\n\n",
                "\n",
                ". ",
                " ",
                ""
            ],
            keep_separator="end",
            strip_whitespace=True
        )

    def _generate_chunk_id(
        self,
        document_id: str,
        page_number: int,
        chunk_index: int
    ) -> str:

        unique_key = (
            f"{document_id}:"
            f"{page_number}:"
            f"{chunk_index}"
        )

        return str(
            uuid5(NAMESPACE_URL, unique_key)
        )

    def chunk_document(
        self,
        document: ExtractedDocument
    ) -> list[DocumentChunk]:

        chunks = []

        for page in document.pages:

            # Keep short pages intact

            if len(page.text) <= self.chunk_size:

                page_chunks = [page.text]

            else:

                page_chunks = self.splitter.split_text(
                    page.text
                )

            for chunk_text in page_chunks:

                chunk_text = chunk_text.strip()

                if not chunk_text:
                    continue

                chunk_index = len(chunks)

                chunk_id = self._generate_chunk_id(
                    document_id=document.document_id,
                    page_number=page.page_number,
                    chunk_index=chunk_index
                )

                chunk = DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=document.document_id,
                    file_name=document.file_name,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                    text=chunk_text,
                    character_count=len(chunk_text)
                )

                chunks.append(chunk)

        if not chunks:

            raise ValueError(
                "No chunks generated from document."
            )

        return chunks