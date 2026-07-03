from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path.cwd() / ".env")

logger = logging.getLogger(__name__)


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "si", "s"}


def _reranker_model_env() -> str:
    model = os.getenv("RERANKER_MODEL", "jina-reranker-v3").strip()
    if model == "BAAI/bge-reranker-v2-m3":
        logger.warning(
            "RERANKER_MODEL=%s pertenece al reranker local anterior; usando jina-reranker-v3.",
            model,
        )
        return "jina-reranker-v3"
    return model


BM25_TOP_K = _int_env("HYBRID_BM25_TOP_K", 40)
EMBEDDING_TOP_K = _int_env("HYBRID_EMBEDDING_TOP_K", 40)
FINAL_TOP_K = _int_env("HYBRID_FINAL_TOP_K", 10)
RRF_K = _int_env("HYBRID_RRF_K", 60)
BM25_WEIGHT = 1.0
EMBEDDING_WEIGHT = 1.0
RERANK_ENABLED = _bool_env("RERANK_ENABLED", True)
RERANK_CANDIDATE_K = _int_env("RERANK_CANDIDATE_K", 30)
RERANK_TOP_K = _int_env("RERANK_TOP_K", 3)
RERANKER_MODEL = _reranker_model_env()
RERANKER_API_URL = os.getenv("RERANKER_API_URL", "https://api.jina.ai/v1/rerank")
RERANKER_TIMEOUT_SECONDS = _int_env("RERANKER_TIMEOUT_SECONDS", 60)
JINA_API_KEY = os.getenv("JINA_API_KEY", "")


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
    reranker_api_url: str = RERANKER_API_URL
    reranker_timeout_seconds: int = RERANKER_TIMEOUT_SECONDS
    jina_api_key: str = JINA_API_KEY
