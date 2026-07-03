from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from src.indexing.embeddings.config import EmbeddingConfig
from src.indexing.embeddings.schemas import EmbeddingChunk
from src.indexing.embeddings.utils import quality_flags, to_chroma_metadata

logger = logging.getLogger(__name__)


def load_chunks_from_file(path: Path, config: EmbeddingConfig) -> tuple[list[EmbeddingChunk], dict[str, Any], Counter[str], int]:
    if not path.exists():
        raise FileNotFoundError(path)
    chunks, root_metadata = _read_chunks_json(path)
    loaded: list[EmbeddingChunk] = []
    skip_reasons: Counter[str] = Counter()
    seen_ids: set[str] = set()
    for chunk in chunks:
        prepared = _prepare_chunk(chunk, root_metadata, config, skip_reasons, seen_ids)
        if prepared is not None:
            loaded.append(prepared)
    return loaded, root_metadata, skip_reasons, len(chunks)


def load_chunks_from_directory(path: Path, config: EmbeddingConfig) -> tuple[list[EmbeddingChunk], list[dict[str, Any]], Counter[str], int, int]:
    if not path.exists():
        raise FileNotFoundError(path)
    chunk_files = sorted(path.rglob("chunks.json"))
    if not chunk_files:
        chunk_files = sorted(path.rglob("*.json"))
    if not chunk_files:
        raise ValueError(f"No se encontraron archivos JSON en {path}.")
    all_chunks: list[EmbeddingChunk] = []
    all_metadata: list[dict[str, Any]] = []
    skip_reasons: Counter[str] = Counter()
    total = 0
    seen_ids: set[str] = set()
    for chunk_file in chunk_files:
        try:
            chunks, root_metadata = _read_chunks_json(chunk_file)
        except ValueError as exc:
            logger.warning("Omitiendo %s: %s", chunk_file, exc)
            skip_reasons["invalid_json_or_schema"] += 1
            continue
        total += len(chunks)
        all_metadata.append(root_metadata)
        for chunk in chunks:
            prepared = _prepare_chunk(chunk, root_metadata, config, skip_reasons, seen_ids)
            if prepared is not None:
                all_chunks.append(prepared)
    return all_chunks, all_metadata, skip_reasons, total, len(chunk_files)


def _read_chunks_json(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON mal formado: {exc}") from exc
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)], {}
    if isinstance(payload, dict) and isinstance(payload.get("chunks"), list):
        return [item for item in payload["chunks"] if isinstance(item, dict)], {key: value for key, value in payload.items() if key != "chunks"}
    raise ValueError("El JSON debe tener una clave raiz 'chunks' o ser una lista de chunks.")


def _prepare_chunk(
    chunk: dict[str, Any],
    root_metadata: dict[str, Any],
    config: EmbeddingConfig,
    skip_reasons: Counter[str],
    seen_ids: set[str],
) -> EmbeddingChunk | None:
    if chunk.get("should_index") is False:
        skip_reasons["should_index_false"] += 1
        return None
    chunk_id = str(chunk.get("chunk_id") or "").strip()
    if not chunk_id:
        skip_reasons["missing_chunk_id"] += 1
        return None
    if chunk_id in seen_ids:
        skip_reasons["duplicate_chunk_id"] += 1
        return None
    content = str(chunk.get("content") or "").strip()
    embedding_text = str(chunk.get(config.field_used) or "").strip()
    used_fallback = False
    if not embedding_text:
        embedding_text = content
        used_fallback = True
    if not embedding_text:
        skip_reasons["empty_embedding_text"] += 1
        return None
    if len(embedding_text) < config.min_chars:
        skip_reasons["below_min_chars"] += 1
        return None
    seen_ids.add(chunk_id)
    pages = chunk.get("pages") or []
    section_path = chunk.get("section_path") or []
    metadata = {
        "chunk_id": chunk_id,
        "document_id": chunk.get("document_id") or root_metadata.get("document_id") or "",
        "source_file": chunk.get("source_file") or root_metadata.get("source_file") or "",
        "pages": pages,
        "section_path": section_path,
        "section_path_text": " > ".join(str(part) for part in section_path),
        "security_level": chunk.get("security_level") or "",
        "security_level_id": int(chunk.get("security_level_id") or 3),
        "token_count": int(chunk.get("token_count") or 0),
        "char_count": int(chunk.get("char_count") or len(content)),
        "chunking_version": root_metadata.get("chunking_version") or "",
        "file_hash_sha256": chunk.get("file_hash_sha256") or root_metadata.get("file_hash_sha256") or "",
        "embedding_model": config.embedding_model,
        "embedding_dimensions": config.embedding_dimensions,
    }
    flags = quality_flags(content, embedding_text, used_fallback, config.min_chars)
    metadata["quality_flags"] = flags
    return EmbeddingChunk(
        chunk_id=chunk_id,
        document_id=str(metadata["document_id"]),
        source_file=str(metadata["source_file"]),
        content=content,
        embedding_text=embedding_text,
        metadata=to_chroma_metadata(metadata),
        quality_flags=flags,
    )
