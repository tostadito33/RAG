from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from src.indexing.embeddings.config import EmbeddingConfig
from src.indexing.embeddings.openai_client import OpenAIEmbeddingClient
from src.indexing.embeddings.storage import get_collection
from src.indexing.embeddings.utils import parse_json_field

logger = logging.getLogger(__name__)


class EmbeddingRetriever:
    """Vector search interface over a persistent Chroma collection."""

    def __init__(self, config: EmbeddingConfig, embedding_client: OpenAIEmbeddingClient | None = None) -> None:
        self.config = config
        self.embedding_client = embedding_client or OpenAIEmbeddingClient(config)
        self.collection = get_collection(config.persist_dir, config.collection_name)

    def search(self, query: str, top_k: int = 10, filters: dict | None = None) -> list[dict[str, Any]]:
        query_embedding = self.embedding_client.embed_query(query)
        chroma_where = _chroma_where(filters or {})
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=max(top_k * 3, top_k),
            where=chroma_where or None,
            include=["documents", "metadatas", "distances"],
        )
        formatted = _format_results(result, top_k, filters or {})
        logger.info("Busqueda embeddings: query=%r resultados=%s", query, len(formatted))
        return formatted


def _chroma_where(filters: dict[str, Any]) -> dict[str, Any]:
    allowed = {"document_id", "source_file", "security_level_id", "chunking_version"}
    clauses = []
    for key, value in filters.items():
        if key not in allowed or value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            clauses.append({key: {"$in": list(value)}})
        else:
            clauses.append({key: value})
    if not clauses:
        return {}
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def _format_results(result: dict[str, Any], top_k: int, filters: dict[str, Any]) -> list[dict[str, Any]]:
    ids = (result.get("ids") or [[]])[0]
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    rows = []
    for chunk_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
        if not _matches_filters(metadata or {}, filters):
            continue
        score = 1.0 / (1.0 + float(distance or 0.0))
        rows.append(_result(str(chunk_id), document or "", metadata or {}, score))
    rows.sort(key=lambda item: item["score"], reverse=True)
    for rank, row in enumerate(rows[:top_k], start=1):
        row["rank"] = rank
    return rows[:top_k]


def _matches_filters(metadata: dict[str, Any], filters: dict[str, Any]) -> bool:
    for key, expected in filters.items():
        if expected is None:
            continue
        value = metadata.get(key)
        if isinstance(expected, (list, tuple, set)):
            if value not in expected:
                return False
        elif value != expected:
            return False
    return True


def _result(chunk_id: str, content: str, metadata: dict[str, Any], score: float) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "document_id": metadata.get("document_id", ""),
        "source_file": metadata.get("source_file", ""),
        "content": content,
        "score": score,
        "rank": 0,
        "retriever": "embedding",
        "metadata": {
            "pages": parse_json_field(metadata.get("pages"), []),
            "section_path": parse_json_field(metadata.get("section_path"), []),
            "security_level": metadata.get("security_level"),
            "security_level_id": metadata.get("security_level_id"),
            "chunking_version": metadata.get("chunking_version"),
            "embedding_model": metadata.get("embedding_model"),
            "embedding_dimensions": metadata.get("embedding_dimensions"),
            "quality_flags": parse_json_field(metadata.get("quality_flags"), []),
        },
    }
