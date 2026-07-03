from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path.cwd() / ".env")


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "si", "s"}


BM25_TOP_K = _int_env("HYBRID_BM25_TOP_K", 40)
EMBEDDING_TOP_K = _int_env("HYBRID_EMBEDDING_TOP_K", 40)
FINAL_TOP_K = _int_env("HYBRID_FINAL_TOP_K", 10)
RRF_K = _int_env("HYBRID_RRF_K", 60)
BM25_WEIGHT = 1.0
EMBEDDING_WEIGHT = 1.0
RERANK_ENABLED = _bool_env("RERANK_ENABLED", True)
RERANK_CANDIDATE_K = _int_env("RERANK_CANDIDATE_K", 30)
RERANK_TOP_K = _int_env("RERANK_TOP_K", 3)
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
RERANKER_MAX_LENGTH = _int_env("RERANKER_MAX_LENGTH", 1024)
RERANKER_BATCH_SIZE = _int_env("RERANKER_BATCH_SIZE", 2)
RERANKER_USE_FP16 = _bool_env("RERANKER_USE_FP16", True)
RERANKER_DEVICE = os.getenv("RERANKER_DEVICE", "auto")


@dataclass(frozen=True)
class HybridRetrievalConfig:
    bm25_index_path: Path = Path("data/indexes/bm25")
    chroma_persist_dir: Path = Path("data/indexes/chroma")
    chroma_collection: str = "rag_chunks_openai"
    bm25_top_k: int = BM25_TOP_K
    embedding_top_k: int = EMBEDDING_TOP_K
    final_top_k: int = FINAL_TOP_K
    rrf_k: int = RRF_K
    bm25_weight: float = BM25_WEIGHT
    embedding_weight: float = EMBEDDING_WEIGHT
    allow_partial: bool = False
    rerank_enabled: bool = RERANK_ENABLED
    rerank_candidate_k: int = RERANK_CANDIDATE_K
    rerank_top_k: int = RERANK_TOP_K
    reranker_model: str = RERANKER_MODEL
    reranker_max_length: int = RERANKER_MAX_LENGTH
    reranker_batch_size: int = RERANKER_BATCH_SIZE
    reranker_use_fp16: bool = RERANKER_USE_FP16
    reranker_device: str = RERANKER_DEVICE


