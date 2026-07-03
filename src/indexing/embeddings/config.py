from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

INDEX_VERSION = "openai_chroma_v1"


@dataclass(frozen=True)
class EmbeddingConfig:
    openai_api_key: str
    embedding_model: str = "text-embedding-3-large"
    embedding_dimensions: int = 3072
    persist_dir: Path = Path("data/indexes/chroma")
    collection_name: str = "rag_chunks_openai"
    batch_size: int = 64
    field_used: str = "content_for_embedding"
    min_chars: int = 20
    index_version: str = INDEX_VERSION


def load_embedding_config(
    *,
    model: str | None = None,
    dimensions: int | None = None,
    persist_dir: str | Path | None = None,
    collection_name: str | None = None,
    batch_size: int | None = None,
    require_api_key: bool = True,
) -> EmbeddingConfig:
    load_dotenv(Path.cwd() / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if require_api_key and not api_key:
        raise RuntimeError("Falta OPENAI_API_KEY en .env o variables de entorno.")
    return EmbeddingConfig(
        openai_api_key=api_key,
        embedding_model=model or os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large"),
        embedding_dimensions=int(dimensions or os.getenv("OPENAI_EMBEDDING_DIMENSIONS", "3072")),
        persist_dir=Path(persist_dir or os.getenv("CHROMA_PERSIST_DIR", "data/indexes/chroma")),
        collection_name=collection_name or os.getenv("CHROMA_COLLECTION_NAME", "rag_chunks_openai"),
        batch_size=int(batch_size or os.getenv("EMBEDDING_BATCH_SIZE", "64")),
    )
