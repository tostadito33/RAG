from __future__ import annotations

import json
import logging
import math
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

from src.indexing.bm25.config import BM25Config
from src.indexing.bm25.schemas import BM25BuildResult, BM25IndexData, IndexedChunk
from src.indexing.bm25.storage import load_index as storage_load_index
from src.indexing.bm25.storage import save_index
from src.indexing.bm25.tokenizer import SpanishBM25Tokenizer

logger = logging.getLogger(__name__)

try:
    from rank_bm25 import BM25Okapi as RankBM25Okapi
except Exception:  # pragma: no cover - exercised only when dependency is absent
    RankBM25Okapi = None


class BM25Indexer:
    """Build, persist and load a local BM25 index over RAG chunks."""

    def __init__(self, config: BM25Config | None = None) -> None:
        self.config = config or BM25Config()
        self.tokenizer = SpanishBM25Tokenizer(
            normalize_accents=self.config.normalize_accents,
            use_stopwords=self.config.use_stopwords,
            version=self.config.tokenizer_version,
        )
        self.index_data: BM25IndexData | None = None

    def build_from_file(self, chunks_file: Path, output_dir: Path | None = None) -> BM25BuildResult:
        chunks_file = chunks_file.resolve()
        if not chunks_file.exists():
            raise FileNotFoundError(chunks_file)
        return self._build([chunks_file], output_dir)

    def build_from_directory(self, input_dir: Path, output_dir: Path | None = None) -> BM25BuildResult:
        input_dir = input_dir.resolve()
        if not input_dir.exists():
            raise FileNotFoundError(input_dir)
        chunk_files = sorted(input_dir.rglob("chunks.json"))
        if not chunk_files:
            chunk_files = sorted(path for path in input_dir.rglob("*.json") if path.name.endswith(".json"))
        if not chunk_files:
            raise ValueError(f"No se encontraron archivos JSON en {input_dir}.")
        return self._build(chunk_files, output_dir)

    def save(self, output_dir: Path) -> None:
        if self.index_data is None:
            raise RuntimeError("No hay indice BM25 construido para guardar.")
        save_index(self.index_data, output_dir)

    @classmethod
    def load(cls, index_dir: Path) -> "BM25Indexer":
        index_data = storage_load_index(index_dir, BM25Config)
        indexer = cls(index_data.config)
        indexer.index_data = index_data
        return indexer

    def _build(self, chunk_files: list[Path], output_dir: Path | None) -> BM25BuildResult:
        start = time.perf_counter()
        indexed_chunks: list[IndexedChunk] = []
        skipped_reasons: Counter[str] = Counter()
        total_chunks = 0
        source_files: set[str] = set()
        chunking_versions: set[str] = set()

        logger.info("Iniciando indexacion BM25 sobre %s archivos.", len(chunk_files))
        for path in chunk_files:
            try:
                chunks, root_metadata = load_chunks_file(path)
            except ValueError as exc:
                logger.warning("Omitiendo %s: %s", path, exc)
                skipped_reasons["invalid_json_or_schema"] += 1
                continue
            total_chunks += len(chunks)
            if root_metadata.get("chunking_version"):
                chunking_versions.add(str(root_metadata["chunking_version"]))
            for chunk in chunks:
                source_files.add(str(chunk.get("source_file") or root_metadata.get("source_file") or ""))
                indexed = self._chunk_to_indexed(chunk, root_metadata, skipped_reasons)
                if indexed is not None:
                    indexed_chunks.append(indexed)

        if not indexed_chunks:
            raise ValueError("No hay chunks validos para indexar en BM25.")

        tokenized_corpus = [chunk.tokens for chunk in indexed_chunks]
        bm25 = _create_bm25(tokenized_corpus)
        stats = self._stats(total_chunks, indexed_chunks, skipped_reasons, source_files, chunking_versions, time.perf_counter() - start)
        self.index_data = BM25IndexData(
            bm25=bm25,
            tokenized_corpus=tokenized_corpus,
            chunks=indexed_chunks,
            chunk_ids=[chunk.chunk_id for chunk in indexed_chunks],
            config=self.config,
            stats=stats,
        )
        if output_dir is not None:
            self.save(output_dir)
        logger.info("BM25 construido: %s chunks indexados, %s omitidos.", stats["num_chunks_indexed"], stats["num_chunks_skipped"])
        return BM25BuildResult(
            output_dir=output_dir or Path(),
            num_chunks_total=stats["num_chunks_total"],
            num_chunks_indexed=stats["num_chunks_indexed"],
            num_chunks_skipped=stats["num_chunks_skipped"],
            skipped_reasons=dict(skipped_reasons),
            stats=stats,
        )

    def _chunk_to_indexed(self, chunk: dict[str, Any], root_metadata: dict[str, Any], skipped_reasons: Counter[str]) -> IndexedChunk | None:
        if chunk.get("should_index") is False:
            skipped_reasons["should_index_false"] += 1
            return None
        text = str(chunk.get(self.config.field_used) or chunk.get("content") or "").strip()
        if not text:
            skipped_reasons["empty_content"] += 1
            return None
        tokens = self.tokenizer.tokenize(_deduplicate_lines(text))
        if len(text) < self.config.min_chars:
            skipped_reasons["below_min_chars"] += 1
            return None
        if len(tokens) < self.config.min_tokens:
            skipped_reasons["below_min_tokens"] += 1
            return None
        chunk_id = str(chunk.get("chunk_id") or "")
        if not chunk_id:
            skipped_reasons["missing_chunk_id"] += 1
            return None
        metadata = {
            "pages": chunk.get("pages") or [],
            "section_path": chunk.get("section_path") or [],
            "security_level": chunk.get("security_level"),
            "security_level_id": chunk.get("security_level_id"),
            "chunking_version": root_metadata.get("chunking_version"),
            "should_index": chunk.get("should_index", True),
        }
        return IndexedChunk(
            chunk_id=chunk_id,
            document_id=str(chunk.get("document_id") or root_metadata.get("document_id") or ""),
            source_file=str(chunk.get("source_file") or root_metadata.get("source_file") or ""),
            content=str(chunk.get("content") or ""),
            text_for_index=text,
            tokens=tokens,
            metadata=metadata,
            quality_flags=_quality_flags(text),
        )

    def _stats(
        self,
        total_chunks: int,
        indexed_chunks: list[IndexedChunk],
        skipped_reasons: Counter[str],
        source_files: set[str],
        chunking_versions: set[str],
        elapsed_seconds: float,
    ) -> dict[str, Any]:
        token_counts = [len(chunk.tokens) for chunk in indexed_chunks]
        return {
            "index_version": self.config.index_version,
            "chunking_version": sorted(chunking_versions),
            "field_used": self.config.field_used,
            "tokenizer_version": self.config.tokenizer_version,
            "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "num_chunks_total": total_chunks,
            "num_chunks_indexed": len(indexed_chunks),
            "num_chunks_skipped": sum(skipped_reasons.values()),
            "skipped_reasons": dict(skipped_reasons),
            "source_files": sorted(source for source in source_files if source),
            "min_token_count": min(token_counts) if token_counts else 0,
            "max_token_count": max(token_counts) if token_counts else 0,
            "avg_token_count": round(mean(token_counts), 2) if token_counts else 0,
            "elapsed_seconds": round(elapsed_seconds, 3),
        }


def load_chunks_file(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON mal formado: {exc}") from exc
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)], {}
    if isinstance(payload, dict) and isinstance(payload.get("chunks"), list):
        chunks = [item for item in payload["chunks"] if isinstance(item, dict)]
        root_metadata = {key: value for key, value in payload.items() if key != "chunks"}
        return chunks, root_metadata
    raise ValueError("El JSON debe tener una clave raiz 'chunks' o ser una lista de chunks.")


def _create_bm25(tokenized_corpus: list[list[str]]):
    if RankBM25Okapi is not None:
        return RankBM25Okapi(tokenized_corpus)
    return LocalBM25Okapi(tokenized_corpus)


class LocalBM25Okapi:
    """Small pickle-friendly BM25 fallback used when rank-bm25 is unavailable."""

    def __init__(self, corpus: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.corpus = corpus
        self.k1 = k1
        self.b = b
        self.doc_len = [len(document) for document in corpus]
        self.avgdl = mean(self.doc_len) if self.doc_len else 0
        self.doc_freqs = [Counter(document) for document in corpus]
        document_frequency: Counter[str] = Counter()
        for document in corpus:
            document_frequency.update(set(document))
        total = len(corpus)
        self.idf = {term: math.log(1 + (total - freq + 0.5) / (freq + 0.5)) for term, freq in document_frequency.items()}

    def get_scores(self, query_tokens: list[str]) -> list[float]:
        scores = []
        for index, frequencies in enumerate(self.doc_freqs):
            score = 0.0
            doc_len = self.doc_len[index] or 1
            for token in query_tokens:
                freq = frequencies.get(token, 0)
                if not freq:
                    continue
                idf = self.idf.get(token, 0.0)
                denominator = freq + self.k1 * (1 - self.b + self.b * doc_len / (self.avgdl or 1))
                score += idf * (freq * (self.k1 + 1) / denominator)
            scores.append(score)
        return scores


def _deduplicate_lines(text: str) -> str:
    output = []
    previous = None
    for line in text.splitlines():
        normalized = " ".join(line.split()).lower()
        if normalized and normalized == previous:
            continue
        output.append(line)
        previous = normalized
    return "\n".join(output)


def _quality_flags(text: str) -> list[str]:
    flags = []
    lowered = text.lower()
    if "[ilegible]" in lowered:
        flags.append("contains_ilegible_marker")
    if "__________" in text:
        flags.append("contains_placeholder_line")
    if len(set(text.split())) < 5 and len(text.split()) > 20:
        flags.append("low_vocabulary_repetition")
    return flags
