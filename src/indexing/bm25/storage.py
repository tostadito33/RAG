from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

from src.indexing.bm25.schemas import BM25IndexData, IndexedChunk

INDEX_FILE = "bm25_index.pkl"
CHUNKS_FILE = "bm25_chunks.json"
CONFIG_FILE = "bm25_config.json"
STATS_FILE = "bm25_stats.json"


def save_index(index_data: BM25IndexData, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / INDEX_FILE).write_bytes(pickle.dumps(index_data.bm25))
    _write_json(output_dir / CHUNKS_FILE, [_chunk_to_dict(chunk) for chunk in index_data.chunks])
    _write_json(output_dir / CONFIG_FILE, index_data.config.__dict__)
    _write_json(output_dir / STATS_FILE, index_data.stats)


def load_index(index_dir: Path, config_cls) -> BM25IndexData:
    if not index_dir.exists():
        raise FileNotFoundError(index_dir)
    for name in [INDEX_FILE, CHUNKS_FILE, CONFIG_FILE, STATS_FILE]:
        if not (index_dir / name).exists():
            raise FileNotFoundError(index_dir / name)
    bm25 = pickle.loads((index_dir / INDEX_FILE).read_bytes())
    chunks_payload = json.loads((index_dir / CHUNKS_FILE).read_text(encoding="utf-8-sig"))
    config_payload = json.loads((index_dir / CONFIG_FILE).read_text(encoding="utf-8-sig"))
    stats = json.loads((index_dir / STATS_FILE).read_text(encoding="utf-8-sig"))
    chunks = [_chunk_from_dict(item) for item in chunks_payload]
    return BM25IndexData(
        bm25=bm25,
        tokenized_corpus=[chunk.tokens for chunk in chunks],
        chunks=chunks,
        chunk_ids=[chunk.chunk_id for chunk in chunks],
        config=config_cls(**config_payload),
        stats=stats,
    )


def _chunk_to_dict(chunk: IndexedChunk) -> dict[str, Any]:
    return {
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "source_file": chunk.source_file,
        "content": chunk.content,
        "text_for_index": chunk.text_for_index,
        "tokens": chunk.tokens,
        "metadata": chunk.metadata,
        "quality_flags": chunk.quality_flags,
    }


def _chunk_from_dict(payload: dict[str, Any]) -> IndexedChunk:
    return IndexedChunk(
        chunk_id=str(payload.get("chunk_id") or ""),
        document_id=str(payload.get("document_id") or ""),
        source_file=str(payload.get("source_file") or ""),
        content=str(payload.get("content") or ""),
        text_for_index=str(payload.get("text_for_index") or ""),
        tokens=list(payload.get("tokens") or []),
        metadata=dict(payload.get("metadata") or {}),
        quality_flags=list(payload.get("quality_flags") or []),
    )


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
