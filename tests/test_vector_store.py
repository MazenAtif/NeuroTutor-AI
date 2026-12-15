import asyncio
import time

from backend.app.core.config import get_settings

from backend.app.services.document_service import (
    DocumentService
)

from backend.app.services.chunking_service import (
    ChunkingService
)

from backend.app.services.embedding_service import (
    EmbeddingService
)

from backend.app.services.vector_store_service import (
    VectorStoreService
)


async def main():

    settings = get_settings()

    settings.initialize_directories()

    document_service = DocumentService(settings)

    chunking_service = ChunkingService(settings)

    embedding_service = EmbeddingService(settings)

    vector_store = VectorStoreService(settings)

    try:

        print("=" * 60)
        print("NeuroTutor Qdrant Integration Test")
        print("=" * 60)

        # Initialize Qdrant

        await vector_store.initialize()

        print("\nCollection initialized successfully!")

        print(
            "Collection:",
            settings.QDRANT_COLLECTION_NAME
        )

        # Extract document

        file_path = (
            settings.DOCUMENTS_DIR / "Lecture1.pdf"
        )

        document = document_service.extract_pdf(
            file_path
        )

        print("\nDocument:", document.file_name)

        # Generate chunks

        chunks = chunking_service.chunk_document(
            document
        )

        print("Total Chunks:", len(chunks))

        # Check existing document

        exists = await vector_store.document_exists(
            document.document_id
        )

        print("Document already indexed:", exists)

        # Generate embeddings

        print("\nGenerating embeddings...")

        texts = [
            chunk.text
            for chunk in chunks
        ]

        start = time.perf_counter()

        embeddings = await embedding_service.embed_documents(
            texts
        )

        duration = time.perf_counter() - start

        print("Embedding Shape:", embeddings.shape)

        print(
            f"Embedding Time: {duration:.3f}s"
        )

        assert embeddings.shape == (
            len(chunks),
            settings.QDRANT_VECTOR_SIZE
        )

        # Store vectors

        print("\nSaving vectors to Qdrant...")

        start = time.perf_counter()

        await vector_store.upsert_chunks(
            chunks=chunks,
            embeddings=embeddings
        )

        duration = time.perf_counter() - start

        print(f"Upsert Time: {duration:.3f}s")

        total_points = await vector_store.count()

        print("Total Points:", total_points)

        assert await vector_store.document_exists(
            document.document_id
        )

        # Verify duplicate prevention

        await vector_store.upsert_chunks(
            chunks=chunks,
            embeddings=embeddings
        )

        assert await vector_store.count() == total_points

        print("Duplicate prevention test passed!")

        # Semantic Search

        queries = [
            "What is deep learning?",
            "How do neural networks learn hierarchical features?",
            "What are the applications of deep learning?"
        ]

        for query in queries:

            print("\n" + "=" * 60)
            print("Query:", query)

            query_vector = (
                await embedding_service.embed_query(
                    query
                )
            )

            results = await vector_store.search(
                query_vector=query_vector,
                document_id=document.document_id,
                top_k=3
            )

            assert len(results) > 0

            for rank, result in enumerate(
                results,
                start=1
            ):

                assert (
                    result.document_id
                    == document.document_id
                )

                print("\n" + "-" * 50)

                print("Rank:", rank)

                print(
                    "Score:",
                    round(result.score, 4)
                )

                print("Source:", result.file_name)

                print("Page:", result.page_number)

                print("Text:", result.text[:200])

        print("\n" + "=" * 60)
        print("Qdrant integration checks passed!")

    finally:

        await vector_store.close()


if __name__ == "__main__":
    asyncio.run(main())