from __future__ import annotations

import logging
import time

from openai import OpenAI

from src.indexing.embeddings.config import EmbeddingConfig

logger = logging.getLogger(__name__)


class OpenAIEmbeddingClient:
    """Small OpenAI embeddings client with batching and retries."""

    def __init__(self, config: EmbeddingConfig) -> None:
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self.config.batch_size):
            batch = texts[start : start + self.config.batch_size]
            embeddings.extend(self._embed_batch(batch))
        if len(embeddings) != len(texts):
            raise RuntimeError(f"OpenAI devolvio {len(embeddings)} embeddings para {len(texts)} textos.")
        return embeddings

    def embed_query(self, query: str) -> list[float]:
        return self._embed_batch([query])[0]

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        last_error: Exception | None = None
        for attempt in range(1, 4):
            try:
                response = self.client.embeddings.create(
                    model=self.config.embedding_model,
                    input=texts,
                    dimensions=self.config.embedding_dimensions,
                )
                return [item.embedding for item in response.data]
            except Exception as exc:  # pragma: no cover - depends on external API
                last_error = exc
                logger.warning("Fallo generando embeddings batch intento %s/3: %s", attempt, exc)
                time.sleep(min(2**attempt, 8))
        raise RuntimeError(f"No se pudieron generar embeddings con OpenAI: {last_error}")
