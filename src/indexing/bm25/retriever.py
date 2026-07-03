from __future__ import annotations

from pathlib import Path
from typing import Any

from src.indexing.bm25.builder import BM25Indexer
from src.indexing.bm25.schemas import BM25IndexData, IndexedChunk
from src.indexing.bm25.tokenizer import SpanishBM25Tokenizer


class BM25Retriever:
    """Search interface over a persisted local BM25 index."""

    def __init__(self, index_data: BM25IndexData) -> None:
        self.index_data = index_data
        self.tokenizer = SpanishBM25Tokenizer(
            normalize_accents=index_data.config.normalize_accents,
            use_stopwords=index_data.config.use_stopwords,
            version=index_data.config.tokenizer_version,
        )

    @classmethod
    def load(cls, index_dir: Path) -> "BM25Retriever":
        return cls(BM25Indexer.load(index_dir).index_data)  # type: ignore[arg-type]

    def search(self, query: str, top_k: int = 10, filters: dict | None = None) -> list[dict[str, Any]]:
        query_tokens = self.tokenizer.tokenize(query)
        if not query_tokens:
            return []
        raw_scores = self.index_data.bm25.get_scores(query_tokens)
        scored = []
        for index, score in enumerate(raw_scores):
            chunk = self.index_data.chunks[index]
            if score <= 0:
                score = _lexical_floor_score(query_tokens, chunk)
                if score <= 0:
                    continue
            if not _matches_filters(chunk, filters or {}):
                continue
            scored.append((float(score), chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [_result(chunk, score, rank) for rank, (score, chunk) in enumerate(scored[:top_k], start=1)]


def _lexical_floor_score(query_tokens: list[str], chunk: IndexedChunk) -> float:
    overlap = set(query_tokens) & set(chunk.tokens)
    if not overlap:
        return 0.0
    return len(overlap) * 1e-9


def _matches_filters(chunk: IndexedChunk, filters: dict[str, Any]) -> bool:
    for key, expected in filters.items():
        value = getattr(chunk, key, None)
        if value is None:
            value = chunk.metadata.get(key)
        if expected is None:
            continue
        if isinstance(expected, (list, tuple, set)):
            if value not in expected:
                return False
        elif value != expected:
            return False
    return True


def _result(chunk: IndexedChunk, score: float, rank: int) -> dict[str, Any]:
    return {
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "source_file": chunk.source_file,
        "content": chunk.content,
        "score": score,
        "rank": rank,
        "retriever": "bm25",
        "metadata": {
            "pages": chunk.metadata.get("pages") or [],
            "section_path": chunk.metadata.get("section_path") or [],
            "security_level": chunk.metadata.get("security_level"),
            "security_level_id": chunk.metadata.get("security_level_id"),
            "chunking_version": chunk.metadata.get("chunking_version"),
            "quality_flags": chunk.quality_flags,
        },
    }


