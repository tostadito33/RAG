from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class EmbeddingChunk:
    chunk_id: str
    document_id: str
    source_file: str
    content: str
    embedding_text: str
    metadata: dict[str, Any]
    quality_flags: list[str] = field(default_factory=list)


@dataclass
class EmbeddingBuildResult:
    persist_dir: Path
    collection_name: str
    num_files_processed: int
    num_chunks_total: int
    num_chunks_indexed: int
    num_chunks_skipped: int
    skip_reasons: dict[str, int]
    stats: dict[str, Any]
