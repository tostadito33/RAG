from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.indexing.bm25.config import BM25Config


@dataclass
class IndexedChunk:
    chunk_id: str
    document_id: str
    source_file: str
    content: str
    text_for_index: str
    tokens: list[str]
    metadata: dict[str, Any]
    quality_flags: list[str] = field(default_factory=list)


@dataclass
class BM25BuildResult:
    output_dir: Path
    num_chunks_total: int
    num_chunks_indexed: int
    num_chunks_skipped: int
    skipped_reasons: dict[str, int]
    stats: dict[str, Any]


@dataclass
class BM25IndexData:
    bm25: Any
    tokenized_corpus: list[list[str]]
    chunks: list[IndexedChunk]
    chunk_ids: list[str]
    config: BM25Config
    stats: dict[str, Any]
