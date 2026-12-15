import numpy as np

from qdrant_client import AsyncQdrantClient, models

from backend.app.core.config import Settings

from backend.app.schemas.document_schema import (
    DocumentChunk
)

from backend.app.schemas.rag_schema import (
    SearchResult
)


class VectorStoreService:

    def __init__(self, settings: Settings):

        self.settings = settings

        self.collection_name = (
            settings.QDRANT_COLLECTION_NAME
        )

        self.vector_size = settings.QDRANT_VECTOR_SIZE

        self.client = AsyncQdrantClient(
            path=str(settings.QDRANT_PATH)
        )

    # ==========================================
    # Initialize Collection
    # ==========================================

    async def initialize(self) -> None:

        exists = await self.client.collection_exists(
            collection_name=self.collection_name
        )

        if not exists:

            await self.client.create_collection(
                collection_name=self.collection_name,

                vectors_config=models.VectorParams(
                    size=self.vector_size,
                    distance=models.Distance.COSINE
                )
            )

        else:

            info = await self.client.get_collection(
                collection_name=self.collection_name
            )

            config = info.config.params.vectors

            if (
                not isinstance(config, models.VectorParams)
                or config.size != self.vector_size
                or config.distance != models.Distance.COSINE
            ):

                raise ValueError(
                    "Existing collection configuration mismatch."
                )

    # ==========================================
    # Upsert Chunks
    # ==========================================

    async def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: np.ndarray
    ) -> None:

        if not chunks:
            raise ValueError("Chunks cannot be empty.")

        if embeddings.shape != (
            len(chunks),
            self.vector_size
        ):

            raise ValueError(
                "Chunks and embeddings dimensions mismatch."
            )

        if not np.isfinite(embeddings).all():

            raise ValueError(
                "Embeddings contain invalid values."
            )

        points = []

        for chunk, vector in zip(chunks, embeddings):

            point = models.PointStruct(
                id=chunk.chunk_id,

                vector=vector.tolist(),

                payload={
                    "document_id": chunk.document_id,
                    "file_name": chunk.file_name,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                    "character_count": chunk.character_count
                }
            )

            points.append(point)

        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True
        )

    # ==========================================
    # Metadata Filter
    # ==========================================

    def _document_filter(
        self,
        document_id: str
    ) -> models.Filter:

        return models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(
                        value=document_id
                    )
                )
            ]
        )

    # ==========================================
    # Semantic Search
    # ==========================================

    async def search(
        self,
        query_vector: np.ndarray,
        document_id: str | None = None,
        top_k: int | None = None
    ) -> list[SearchResult]:

        limit = (
            top_k
            if top_k is not None
            else self.settings.TOP_K
        )

        if limit <= 0:
            raise ValueError("top_k must be positive.")

        if query_vector.shape not in [
            (self.vector_size,),
            (1, self.vector_size)
        ]:

            raise ValueError(
                "Invalid query vector shape."
            )

        if not np.isfinite(query_vector).all():

            raise ValueError(
                "Invalid query vector values."
            )

        query_filter = None

        if document_id is not None:

            query_filter = self._document_filter(
                document_id
            )

        response = await self.client.query_points(
            collection_name=self.collection_name,

            query=query_vector.flatten().tolist(),

            query_filter=query_filter,

            limit=limit,

            with_payload=True,

            with_vectors=False
        )

        results = []

        for point in response.points:

            payload = point.payload or {}

            result = SearchResult(
                chunk_id=str(point.id),
                document_id=payload["document_id"],
                file_name=payload["file_name"],
                page_number=payload["page_number"],
                chunk_index=payload["chunk_index"],
                text=payload["text"],
                score=point.score
            )

            results.append(result)

        return results

    # ==========================================
    # Check Document
    # ==========================================

    async def document_exists(
        self,
        document_id: str
    ) -> bool:

        result = await self.client.count(
            collection_name=self.collection_name,
            count_filter=self._document_filter(document_id),
            exact=True
        )

        return result.count > 0

    # ==========================================
    # Delete Document
    # ==========================================

    async def delete_document(
        self,
        document_id: str
    ) -> None:

        await self.client.delete(
            collection_name=self.collection_name,

            points_selector=models.FilterSelector(
                filter=self._document_filter(document_id)
            ),

            wait=True
        )

    # ==========================================
    # Count Points
    # ==========================================

    async def count(self) -> int:

        result = await self.client.count(
            collection_name=self.collection_name,
            exact=True
        )

        return result.count

    # ==========================================
    # Close Connection
    # ==========================================

    async def close(self) -> None:

        await self.client.close()