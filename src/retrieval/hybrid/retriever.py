from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

from src.indexing.bm25 import BM25Retriever
from src.indexing.embeddings.config import load_embedding_config
from src.indexing.embeddings.retriever import EmbeddingRetriever
from src.retrieval.hybrid.config import (
    BM25_TOP_K,
    EMBEDDING_TOP_K,
    FINAL_TOP_K,
    RERANK_CANDIDATE_K,
    RERANK_ENABLED,
    RERANK_TOP_K,
    RERANKER_BATCH_SIZE,
    RERANKER_DEVICE,
    RERANKER_MAX_LENGTH,
    RERANKER_MODEL,
    RERANKER_USE_FP16,
    RRF_K,
    HybridRetrievalConfig,
)
from src.retrieval.hybrid.filters import add_security_pre_filter, apply_post_filters, pre_filters
from src.retrieval.hybrid.reranker import BGEReranker, BaseReranker, RerankerConfig
from src.retrieval.hybrid.rrf import fuse_rankings
from src.retrieval.hybrid.schemas import RetrievalDiagnostics

logger = logging.getLogger(__name__)


class HybridRetriever:
    def __init__(
        self,
        bm25_index_path: str | Path,
        chroma_persist_dir: str | Path,
        chroma_collection: str,
        bm25_top_k: int = BM25_TOP_K,
        embedding_top_k: int = EMBEDDING_TOP_K,
        final_top_k: int = FINAL_TOP_K,
        rrf_k: int = RRF_K,
        bm25_weight: float = 1.0,
        embedding_weight: float = 1.0,
        allow_partial: bool = False,
        rerank_enabled: bool = RERANK_ENABLED,
        reranker_model: str = RERANKER_MODEL,
        rerank_candidate_k: int = RERANK_CANDIDATE_K,
        rerank_top_k: int = RERANK_TOP_K,
        reranker_max_length: int = RERANKER_MAX_LENGTH,
        reranker_batch_size: int = RERANKER_BATCH_SIZE,
        reranker_use_fp16: bool = RERANKER_USE_FP16,
        reranker_device: str = RERANKER_DEVICE,
        reranker: BaseReranker | None = None,
    ) -> None:
        self.config = HybridRetrievalConfig(
            bm25_index_path=Path(bm25_index_path),
            chroma_persist_dir=Path(chroma_persist_dir),
            chroma_collection=chroma_collection,
            bm25_top_k=bm25_top_k,
            embedding_top_k=embedding_top_k,
            final_top_k=final_top_k,
            rrf_k=rrf_k,
            bm25_weight=bm25_weight,
            embedding_weight=embedding_weight,
            allow_partial=allow_partial,
            rerank_enabled=rerank_enabled,
            reranker_model=reranker_model,
            rerank_candidate_k=rerank_candidate_k,
            rerank_top_k=rerank_top_k,
            reranker_max_length=reranker_max_length,
            reranker_batch_size=reranker_batch_size,
            reranker_use_fp16=reranker_use_fp16,
            reranker_device=reranker_device,
        )
        _validate_config(self.config)
        self.bm25 = BM25Retriever.load(self.config.bm25_index_path)
        embedding_config = load_embedding_config(
            persist_dir=self.config.chroma_persist_dir,
            collection_name=self.config.chroma_collection,
        )
        self.embedding = EmbeddingRetriever(embedding_config)
        self.reranker = reranker
        if self.config.rerank_enabled and self.reranker is None:
            self.reranker = BGEReranker(
                RerankerConfig(
                    model_name=self.config.reranker_model,
                    max_length=self.config.reranker_max_length,
                    batch_size=self.config.reranker_batch_size,
                    use_fp16=self.config.reranker_use_fp16,
                    device=self.config.reranker_device,
                )
            )
        self.last_diagnostics = RetrievalDiagnostics()

    def search(self, query: str, filters: dict | None = None, max_security_level: int | None = None) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            raise ValueError("La query no puede estar vacia.")
        start_total = time.perf_counter()
        filters = filters or {}
        retriever_filters = add_security_pre_filter(pre_filters(filters), max_security_level)
        diagnostics = RetrievalDiagnostics()

        bm25_results = self._safe_search("bm25", query, self.config.bm25_top_k, retriever_filters, diagnostics)
        embedding_results = self._safe_search("embedding", query, self.config.embedding_top_k, retriever_filters, diagnostics)
        diagnostics.bm25_count = len(bm25_results)
        diagnostics.embedding_count = len(embedding_results)

        start_fusion = time.perf_counter()
        fusion_top_k = self.config.final_top_k
        if self.config.rerank_enabled:
            fusion_top_k = max(self.config.final_top_k, self.config.rerank_candidate_k)
        fused = fuse_rankings(
            [bm25_results, embedding_results],
            weights={"bm25": self.config.bm25_weight, "embedding": self.config.embedding_weight},
            rrf_k=self.config.rrf_k,
            final_top_k=fusion_top_k,
        )
        fused = apply_post_filters(fused, filters, max_security_level=max_security_level)
        diagnostics.timings["rrf_ms"] = round((time.perf_counter() - start_fusion) * 1000, 2)
        if self.config.rerank_enabled and self.reranker is not None:
            start_rerank = time.perf_counter()
            fused = self.reranker.rerank(query, fused, self.config.rerank_top_k)
            diagnostics.timings["reranker_ms"] = round((time.perf_counter() - start_rerank) * 1000, 2)
            diagnostics.reranked_count = len(fused)
        else:
            fused = fused[: self.config.final_top_k]
        diagnostics.timings["total_ms"] = round((time.perf_counter() - start_total) * 1000, 2)
        diagnostics.hybrid_count = len(fused)
        self.last_diagnostics = diagnostics
        logger.info(
            "Hybrid search query=%r bm25=%s embedding=%s fused=%s filters=%s timings=%s",
            query,
            diagnostics.bm25_count,
            diagnostics.embedding_count,
            diagnostics.hybrid_count,
            filters,
            diagnostics.timings,
        )
        return fused

    def raw_results(
        self,
        query: str,
        filters: dict | None = None,
        max_security_level: int | None = None,
        rrf_top_k: int | None = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        filters = add_security_pre_filter(pre_filters(filters or {}), max_security_level)
        bm25_results = self.bm25.search(query, top_k=self.config.bm25_top_k, filters=filters)
        embedding_results = self.embedding.search(query, top_k=self.config.embedding_top_k, filters=filters)
        hybrid = fuse_rankings(
            [bm25_results, embedding_results],
            weights={"bm25": self.config.bm25_weight, "embedding": self.config.embedding_weight},
            rrf_k=self.config.rrf_k,
            final_top_k=rrf_top_k or self.config.final_top_k,
        )
        hybrid = apply_post_filters(hybrid, filters, max_security_level=max_security_level)
        return bm25_results, embedding_results, hybrid

    def _safe_search(
        self,
        retriever_name: str,
        query: str,
        top_k: int,
        filters: dict[str, Any],
        diagnostics: RetrievalDiagnostics,
    ) -> list[dict[str, Any]]:
        start = time.perf_counter()
        try:
            retriever = self.bm25 if retriever_name == "bm25" else self.embedding
            results = retriever.search(query, top_k=top_k, filters=filters)
            diagnostics.timings[f"{retriever_name}_ms"] = round((time.perf_counter() - start) * 1000, 2)
            return results
        except Exception as exc:
            diagnostics.warnings.append(f"{retriever_name} fallo: {exc}")
            if self.config.allow_partial:
                logger.warning("%s fallo, devolviendo parcial: %s", retriever_name, exc)
                return []
            raise


def _validate_config(config: HybridRetrievalConfig) -> None:
    if not config.bm25_index_path.exists():
        raise FileNotFoundError(config.bm25_index_path)
    if not config.chroma_persist_dir.exists():
        raise FileNotFoundError(config.chroma_persist_dir)
    if config.final_top_k > config.bm25_top_k + config.embedding_top_k:
        raise ValueError("final_top_k debe ser <= bm25_top_k + embedding_top_k.")
    if config.rerank_enabled and config.rerank_top_k > config.rerank_candidate_k:
        raise ValueError("rerank_top_k debe ser <= rerank_candidate_k.")
    if config.rerank_enabled and config.rerank_candidate_k > config.bm25_top_k + config.embedding_top_k:
        raise ValueError("rerank_candidate_k debe ser <= bm25_top_k + embedding_top_k.")
    if config.rerank_enabled and config.rerank_top_k <= 0:
        raise ValueError("rerank_top_k debe ser mayor que 0.")
    if config.reranker_batch_size <= 0:
        raise ValueError("reranker_batch_size debe ser mayor que 0.")
    if config.reranker_max_length <= 0:
        raise ValueError("reranker_max_length debe ser mayor que 0.")
    if config.rrf_k <= 0:
        raise ValueError("rrf_k debe ser mayor que 0.")
    if config.bm25_weight <= 0 or config.embedding_weight <= 0:
        raise ValueError("Los pesos de retrievers deben ser positivos.")


