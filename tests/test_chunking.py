import time
from statistics import mean

from backend.app.core.config import get_settings

from backend.app.services.document_service import (
    DocumentService
)

from backend.app.services.chunking_service import (
    ChunkingService
)


def main():

    settings = get_settings()

    document_service = DocumentService(settings)

    chunking_service = ChunkingService(settings)

    print("=" * 60)
    print("NeuroTutor Chunking Service Test")
    print("=" * 60)

    file_path = (
        settings.DOCUMENTS_DIR / "Lecture1.pdf"
    )

    # Extract PDF

    document = document_service.extract_pdf(
        file_path
    )

    # Generate chunks

    start = time.perf_counter()

    chunks = chunking_service.chunk_document(
        document
    )

    duration = time.perf_counter() - start

    # Statistics

    sizes = [
        chunk.character_count
        for chunk in chunks
    ]

    print("\nDocument:", document.file_name)

    print("Total Pages:", document.total_pages)

    print("Total Chunks:", len(chunks))

    print("Minimum Chunk Size:", min(sizes))

    print("Maximum Chunk Size:", max(sizes))

    print(
        "Average Chunk Size:",
        round(mean(sizes), 2)
    )

    print(f"Chunking Time: {duration:.4f}s")

    # Preview

    for chunk in chunks[:3]:

        print("\n" + "-" * 60)

        print("Chunk ID:", chunk.chunk_id)

        print("Chunk Index:", chunk.chunk_index)

        print("Page Number:", chunk.page_number)

        print("Characters:", chunk.character_count)

        print("\nText Preview:\n")

        print(chunk.text[:300])

    # Validate unique IDs

    chunk_ids = [
        chunk.chunk_id
        for chunk in chunks
    ]

    assert len(chunk_ids) == len(set(chunk_ids))

    # Validate chunk sizes

    assert all(
        0 < chunk.character_count <= settings.CHUNK_SIZE
        for chunk in chunks
    )

    # Validate metadata

    assert all(
        chunk.document_id == document.document_id
        for chunk in chunks
    )

    # Validate page coverage

    original_pages = {
        page.page_number
        for page in document.pages
    }

    chunk_pages = {
        chunk.page_number
        for chunk in chunks
    }

    assert original_pages == chunk_pages

    # Validate deterministic IDs

    repeated_chunks = chunking_service.chunk_document(
        document
    )

    assert chunk_ids == [
        chunk.chunk_id
        for chunk in repeated_chunks
    ]

    print("\n" + "=" * 60)

    print("All chunking tests passed!")


if __name__ == "__main__":
    main()