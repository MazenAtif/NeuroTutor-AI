import asyncio
import time
import numpy as np

from sklearn.metrics.pairwise import cosine_similarity

from backend.app.core.config import get_settings
from backend.app.services.embedding_service import (
    EmbeddingService
)


async def main():

    settings = get_settings()

    service = EmbeddingService(settings)

    print("=" * 55)
    print("NeuroTutor Embedding Service Test")
    print("=" * 55)

    # Test 1: Intent Embedding

    print("\nTest 1: Intent Embedding")

    start = time.perf_counter()

    intent_vector = await service.embed_intent(
        "Explain how neural networks work"
    )

    duration = time.perf_counter() - start

    print("Shape:", intent_vector.shape)
    print("Data Type:", intent_vector.dtype)
    print("Time:", round(duration, 3), "seconds")

    assert intent_vector.shape == (1, 384)
    assert np.isfinite(intent_vector).all()

    # Test 2: Document Embeddings

    print("\nTest 2: Document Embeddings")

    documents = [
        "CNNs are commonly used for image recognition.",
        "RNNs process sequential data.",
        "Dropout helps reduce overfitting.",
        "SQL is used to query relational databases.",
        "Backpropagation computes gradients."
    ]

    document_vectors = await service.embed_documents(
        documents
    )

    print("Documents Shape:", document_vectors.shape)

    assert document_vectors.shape[0] == len(documents)

    # Test 3: Query Embedding

    print("\nTest 3: Query Embedding")

    query = "Which model is used to recognize images?"

    query_vector = await service.embed_query(query)

    print("Query Shape:", query_vector.shape)

    assert query_vector.shape[1] == document_vectors.shape[1]

    # Test 4: Semantic Search

    print("\nTest 4: Semantic Search")

    scores = cosine_similarity(
        query_vector,
        document_vectors
    )[0]

    ranked_indices = np.argsort(scores)[::-1]

    print("\nQuery:", query)

    print("\nRanked Results:\n")

    for rank, idx in enumerate(ranked_indices, start=1):

        print(
            f"{rank}. Score: {scores[idx]:.4f}"
            f" | {documents[idx]}"
        )

    assert ranked_indices[0] == 0

    # Test 5: Batch Processing

    print("\nTest 5: Batch Processing")

    batch_texts = [
        f"Machine learning example number {i}"
        for i in range(70)
    ]

    batch_vectors = await service.embed_documents(
        batch_texts
    )

    print("Batch Shape:", batch_vectors.shape)

    assert batch_vectors.shape[0] == 70
    assert np.isfinite(batch_vectors).all()

    print("\nAll embedding service tests passed!")


if __name__ == "__main__":
    asyncio.run(main())