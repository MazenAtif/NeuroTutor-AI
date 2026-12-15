import asyncio
from backend.app.core.config import get_settings
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.vector_store_service import VectorStoreService
from backend.app.services.llm_service import LLMService
from backend.app.services.rag_service import RAGService

async def main():
    settings = get_settings()
    store = VectorStoreService(settings)
    emb = EmbeddingService(settings)
    rag = RAGService(settings, emb, store, LLMService(settings))
    try:
        await store.initialize()
        if not await store.count():
            raise RuntimeError("No indexed lectures found")
        failures = []
        for question in [
            "What is deep learning?",
            "How do neural networks learn hierarchical features?",
            "What are the applications of deep learning?",
            "What is the capital of Japan?"
        ]:
            print("\n", question)
            vector = await emb.embed_query(question)
            old = await store.search(vector, top_k=3)
            new = await rag.retrieve(question, top_k=3)
            for name, hits in [("Semantic", old), ("Hybrid", new)]:
                print(name, [(r.page_number, r.text.splitlines()[0]) for r in hits])
            result = await rag.answer(question, top_k=3)
            print(result.answer)
            for i, s in enumerate(result.sources, 1):
                print(f"[S{i}] {s.file_name} | Page {s.page_number}")
            print(f"Answer time: {result.response_time:.2f}s")
            if question == "What is the capital of Japan?":
                if result.sources or not result.answer.startswith("I could not find enough information"):
                    failures.append(question)
            elif not result.sources:
                failures.append(question)
        if failures:
            raise AssertionError(f"Check citations or abstention for: {failures}")
        print("Citation presence and abstention checks passed.")
    finally:
        await store.close()

if __name__ == "__main__":
    asyncio.run(main())
