from __future__ import annotations

import logging
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

from src.indexing.embeddings.chunk_loader import load_chunks_from_directory, load_chunks_from_file
from src.indexing.embeddings.config import EmbeddingConfig
from src.indexing.embeddings.openai_client import OpenAIEmbeddingClient
from src.indexing.embeddings.schemas import EmbeddingBuildResult, EmbeddingChunk
from src.indexing.embeddings.storage import get_collection, reset_collection, write_index_files

logger = logging.getLogger(__name__)


class EmbeddingIndexer:
    """Build a persistent Chroma vector index from RAG chunks using OpenAI embeddings."""

    def __init__(self, config: EmbeddingConfig, embedding_client: OpenAIEmbeddingClient | None = None) -> None:
        self.config = config
        self.embedding_client = embedding_client or OpenAIEmbeddingClient(config)

    def build_from_file(self, chunks_file: Path, replace: bool = False) -> EmbeddingBuildResult:
        chunks, root_metadata, skip_reasons, total = load_chunks_from_file(chunks_file, self.config)
        return self._build(chunks, [root_metadata], skip_reasons, total, 1, replace)

    def build_from_directory(self, input_dir: Path, replace: bool = False) -> EmbeddingBuildResult:
        chunks, root_metadata, skip_reasons, total, files = load_chunks_from_directory(input_dir, self.config)
        return self._build(chunks, root_metadata, skip_reasons, total, files, replace)

    def _build(
        self,
        chunks: list[EmbeddingChunk],
        root_metadata: list[dict[str, Any]],
        skip_reasons: Counter[str],
        total_chunks: int,
        files_processed: int,
        replace: bool,
    ) -> EmbeddingBuildResult:
        if not chunks:
            raise ValueError("No hay chunks validos para indexar con embeddings.")
        start = time.perf_counter()
        collection = reset_collection(self.config.persist_dir, self.config.collection_name) if replace else get_collection(
            self.config.persist_dir, self.config.collection_name
        )
        logger.info(
            "Generando embeddings OpenAI: modelo=%s dimensiones=%s chunks=%s",
            self.config.embedding_model,
            self.config.embedding_dimensions,
            len(chunks),
        )
        texts = [chunk.embedding_text for chunk in chunks]
        embeddings = self.embedding_client.embed_texts(texts)
        indexed_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        metadatas = []
        for chunk in chunks:
            metadata = dict(chunk.metadata)
            metadata["indexed_at"] = indexed_at
            metadatas.append(metadata)
        collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            embeddings=embeddings,
            documents=[chunk.content for chunk in chunks],
            metadatas=metadatas,
        )
        stats = self._stats(chunks, root_metadata, skip_reasons, total_chunks, files_processed, time.perf_counter() - start)
        write_index_files(self.config.persist_dir, self._config_payload(root_metadata), stats)
        logger.info("Indice embeddings construido: %s chunks indexados, %s omitidos.", len(chunks), sum(skip_reasons.values()))
        return EmbeddingBuildResult(
            persist_dir=self.config.persist_dir,
            collection_name=self.config.collection_name,
            num_files_processed=files_processed,
            num_chunks_total=total_chunks,
            num_chunks_indexed=len(chunks),
            num_chunks_skipped=sum(skip_reasons.values()),
            skip_reasons=dict(skip_reasons),
            stats=stats,
        )

    def _config_payload(self, root_metadata: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "index_version": self.config.index_version,
            "embedding_model": self.config.embedding_model,
            "embedding_dimensions": self.config.embedding_dimensions,
            "collection_name": self.config.collection_name,
            "persist_dir": str(self.config.persist_dir),
            "field_used": self.config.field_used,
            "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "chunking_versions": sorted({str(item.get("chunking_version")) for item in root_metadata if item.get("chunking_version")}),
            "source_files": sorted({str(item.get("source_file")) for item in root_metadata if item.get("source_file")}),
        }

    def _stats(
        self,
        chunks: list[EmbeddingChunk],
        root_metadata: list[dict[str, Any]],
        skip_reasons: Counter[str],
        total_chunks: int,
        files_processed: int,
        elapsed_seconds: float,
    ) -> dict[str, Any]:
        lengths = [len(chunk.embedding_text) for chunk in chunks]
        return {
            "num_files_processed": files_processed,
            "num_chunks_total": total_chunks,
            "num_chunks_indexed": len(chunks),
            "num_chunks_skipped": sum(skip_reasons.values()),
            "skip_reasons": dict(skip_reasons),
            "avg_embedding_text_chars": round(mean(lengths), 2) if lengths else 0,
            "min_embedding_text_chars": min(lengths) if lengths else 0,
            "max_embedding_text_chars": max(lengths) if lengths else 0,
            "embedding_model": self.config.embedding_model,
            "embedding_dimensions": self.config.embedding_dimensions,
            "collection_name": self.config.collection_name,
            "persist_dir": str(self.config.persist_dir),
            "elapsed_seconds": round(elapsed_seconds, 3),
        }
