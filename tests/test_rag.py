import asyncio

from backend.app.core.config import get_settings

from backend.app.services.embedding_service import (
    EmbeddingService
)

from backend.app.services.vector_store_service import (
    VectorStoreService
)

from backend.app.services.llm_service import (
    LLMService
)

from backend.app.services.rag_service import (
    RAGService
)


async def main():

    settings = get_settings()

    embedding_service = EmbeddingService(settings)

    llm_service = LLMService(settings)

    vector_store = VectorStoreService(settings)

    try:

        await vector_store.initialize()

        rag_service = RAGService(
            settings=settings,
            embedding_service=embedding_service,
            vector_store=vector_store,
            llm_service=llm_service
        )

        total_points = await vector_store.count()

        print("=" * 60)
        print("NeuroTutor RAG Integration Test")
        print("=" * 60)

        print("\nStored Vectors:", total_points)

        if total_points == 0:

            raise RuntimeError(
                "No indexed documents found."
            )

        questions = [

            "What is deep learning?",

            "How do neural networks learn hierarchical features?",

            "What are the applications of deep learning?",

            "What is the capital of Japan?"
        ]

        for question in questions:

            print("\n" + "=" * 60)

            print("Question:", question)

            print("=" * 60)

            response = await rag_service.answer(
                question=question,
                top_k=3
            )

            print("\nAnswer:\n")

            print(response.answer)

            print("\nSources:")

            for source in response.sources:

                print(
                    f"- {source.file_name} "
                    f"| Page {source.page_number} "
                    f"| Score: {source.score:.4f}"
                )

            print(
                "\nRetrieved Chunks:",
                response.retrieved_chunks
            )

            print(
                f"Response Time: "
                f"{response.response_time:.3f}s"
            )

            assert response.answer.strip()
            assert response.retrieved_chunks > 0

        print("\n" + "=" * 60)

        print("RAG integration checks completed!")

    finally:

        await vector_store.close()


if __name__ == "__main__":
    asyncio.run(main())