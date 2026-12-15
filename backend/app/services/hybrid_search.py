"""Hybrid retrieval for a small, local collection. No second persistent index."""
import asyncio
from sklearn.feature_extraction.text import TfidfVectorizer
from backend.app.schemas.rag_schema import SearchResult
from backend.app.services.vector_store_service import VectorStoreService


async def read_chunks(store: VectorStoreService, document_id=None):
    scope = store._document_filter(document_id) if document_id is not None else None
    offset = None
    chunks = []
    while True:
        records, offset = await store.client.scroll(
            collection_name=store.collection_name, scroll_filter=scope,
            offset=offset, limit=128, with_payload=True, with_vectors=False
        )
        for record in records:
            data = record.payload or {}
            chunks.append(SearchResult(
                chunk_id=str(record.id), document_id=data["document_id"],
                file_name=data["file_name"], page_number=data["page_number"],
                chunk_index=data["chunk_index"], text=data["text"], score=0.0
            ))
        if offset is None:
            return chunks


def keyword_search(question, chunks, limit):
    if not chunks:
        return []
    # Boost the slide heading. A short title often names the application.
    docs = [c.text for c in chunks]
    titles = [text.splitlines()[0] for text in docs]
    tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    try:
        matrix = tfidf.fit_transform(docs)
    except ValueError as exc:
        if "empty vocabulary" in str(exc):
            return []
        raise
    query = tfidf.transform([question])
    body = (matrix @ query.T).toarray().ravel()
    heading = (tfidf.transform(titles) @ query.T).toarray().ravel()
    scores = body + 0.5 * heading
    return [chunks[i] for i in (-scores).argsort()[:limit] if scores[i] > 0]


def fuse(semantic, lexical, limit, k=10):
    # RRF combines positions. The returned score is NOT a cosine similarity.
    scores, by_id = {}, {}
    for ranking in (semantic, lexical):
        for rank, chunk in enumerate(ranking, 1):
            key = chunk.chunk_id
            scores[key] = scores.get(key, 0.0) + 1 / (k + rank)
            by_id[key] = chunk
    order = sorted(scores, key=scores.get, reverse=True)
    return [by_id[key].model_copy(update={"score": scores[key]})
            for key in order[:limit]]


async def hybrid_search(store, question, vector, document_id, limit):
    if limit < 1:
        raise ValueError("top_k must be positive")
    pool = max(10, 3 * limit)
    semantic = await store.search(vector, document_id=document_id, top_k=pool)
    chunks = await read_chunks(store, document_id)
    lexical = await asyncio.to_thread(keyword_search, question, chunks, pool)
    return fuse(semantic, lexical, limit)
