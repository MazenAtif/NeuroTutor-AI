import httpx
import numpy as np

from backend.app.core.config import Settings


class EmbeddingService:

    def __init__(self, settings: Settings):

        self.settings = settings
        self.base_url = settings.OLLAMA_BASE_URL
        self.timeout = settings.OLLAMA_TIMEOUT
        self.batch_size = settings.EMBEDDING_BATCH_SIZE

    async def _embed_batch(
        self,
        texts: list[str],
        model: str
    ) -> np.ndarray:

        payload = {
            "model": model,
            "input": texts,
            "truncate": False,
            "keep_alive": getattr(
                self.settings,
                "OLLAMA_KEEP_ALIVE",
                "30m"
            )
        }

        try:

            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/embed",
                    json=payload
                )

                response.raise_for_status()

                result = response.json()

                embeddings = np.asarray(
                    result["embeddings"],
                    dtype=np.float32
                )

                if (
                    embeddings.ndim != 2
                    or embeddings.shape[0] != len(texts)
                    or embeddings.shape[1] == 0
                ):
                    raise ValueError(
                        "Invalid embedding dimensions."
                    )

                if not np.isfinite(embeddings).all():
                    raise ValueError(
                        "Embeddings contain invalid values."
                    )

                return embeddings

        except httpx.ConnectError as error:

            raise RuntimeError(
                "Cannot connect to Ollama."
            ) from error

        except httpx.TimeoutException as error:

            raise RuntimeError(
                "Embedding request timed out."
            ) from error

        except httpx.HTTPStatusError as error:

            raise RuntimeError(
                f"Embedding error: {error.response.text}"
            ) from error

    async def embed_texts(
        self,
        texts: list[str],
        model: str
    ) -> np.ndarray:

        if not texts:
            raise ValueError("Texts cannot be empty.")

        if any(not text.strip() for text in texts):
            raise ValueError(
                "Text entries cannot be blank."
            )

        batches = []

        for i in range(0, len(texts), self.batch_size):

            batch = texts[i:i + self.batch_size]

            embeddings = await self._embed_batch(
                texts=batch,
                model=model
            )

            batches.append(embeddings)

        return np.vstack(batches)

    async def embed_intent(
        self,
        text: str
    ) -> np.ndarray:

        return await self.embed_texts(
            texts=[text],
            model=self.settings.INTENT_EMBEDDING_MODEL
        )

    async def embed_documents(
        self,
        texts: list[str]
    ) -> np.ndarray:

        return await self.embed_texts(
            texts=texts,
            model=self.settings.RAG_EMBEDDING_MODEL
        )

    async def embed_query(
        self,
        query: str
    ) -> np.ndarray:

        return await self.embed_texts(
            texts=[query],
            model=self.settings.RAG_EMBEDDING_MODEL
        )