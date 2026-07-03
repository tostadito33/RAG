from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_eval_dataset(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def evaluate_results(dataset: list[dict[str, Any]], search_fn, top_k: int) -> dict[str, Any]:
    hits = {1: 0, 3: 0, 5: 0, 10: 0}
    reciprocal_ranks = []
    failures = []
    for item in dataset:
        results = search_fn(item["query"])
        rank = _expected_rank(item, results)
        if rank is None:
            failures.append({"id": item.get("id"), "query": item.get("query")})
            reciprocal_ranks.append(0.0)
            continue
        reciprocal_ranks.append(1.0 / rank)
        for k in hits:
            if rank <= min(k, top_k):
                hits[k] += 1
    total = len(dataset) or 1
    return {
        "num_questions": len(dataset),
        "hit@1": hits[1] / total,
        "hit@3": hits[3] / total,
        "hit@5": hits[5] / total,
        "hit@10": hits[10] / total,
        "MRR": sum(reciprocal_ranks) / total,
        "failures": failures,
    }


def evaluate_retrieval_modes(
    dataset: list[dict[str, Any]],
    retriever: Any,
    *,
    filters: dict[str, Any] | None = None,
    max_security_level: int | None = None,
    top_k: int = 10,
) -> dict[str, Any]:
    mode_results: dict[str, list[list[dict[str, Any]]]] = {
        "bm25": [],
        "embeddings": [],
        "hybrid_rrf": [],
        "hybrid_rrf_reranked": [],
    }
    question_diagnostics = []
    filters = filters or {}
    for item in dataset:
        bm25, embedding, rrf = retriever.raw_results(
            item["query"],
            filters=filters,
            max_security_level=max_security_level,
            rrf_top_k=retriever.config.rerank_candidate_k,
        )
        reranked = retriever.reranker.rerank(item["query"], rrf, retriever.config.rerank_top_k) if retriever.reranker else []
        mode_results["bm25"].append(bm25[:top_k])
        mode_results["embeddings"].append(embedding[:top_k])
        mode_results["hybrid_rrf"].append(rrf[:top_k])
        mode_results["hybrid_rrf_reranked"].append(reranked[:top_k])
        rrf_rank = _expected_rank(item, rrf)
        rerank_rank = _expected_rank(item, reranked)
        question_diagnostics.append(
            {
                "id": item.get("id"),
                "query": item.get("query"),
                "candidate_status": _candidate_status(rrf_rank, rerank_rank),
                "rrf_rank": rrf_rank,
                "reranked_rank": rerank_rank,
            }
        )

    metrics = {
        name: _metrics_from_ranked_lists(dataset, ranked_lists, top_k)
        for name, ranked_lists in mode_results.items()
    }
    metrics["question_diagnostics"] = question_diagnostics
    return metrics


def _metrics_from_ranked_lists(dataset: list[dict[str, Any]], ranked_lists: list[list[dict[str, Any]]], top_k: int) -> dict[str, Any]:
    hits = {1: 0, 3: 0, 5: 0, 10: 0}
    reciprocal_ranks = []
    failures = []
    for item, results in zip(dataset, ranked_lists):
        rank = _expected_rank(item, results)
        if rank is None:
            failures.append({"id": item.get("id"), "query": item.get("query")})
            reciprocal_ranks.append(0.0)
            continue
        reciprocal_ranks.append(1.0 / rank)
        for k in hits:
            if rank <= min(k, top_k):
                hits[k] += 1
    total = len(dataset) or 1
    return {
        "num_questions": len(dataset),
        "hit@1": hits[1] / total,
        "hit@3": hits[3] / total,
        "hit@5": hits[5] / total,
        "hit@10": hits[10] / total,
        "MRR": sum(reciprocal_ranks) / total,
        "failures": failures,
    }


def _candidate_status(rrf_rank: int | None, rerank_rank: int | None) -> str:
    if rrf_rank is None:
        return "no_llego_a_candidatos_rrf"
    if rerank_rank is None:
        return "llego_a_rrf_pero_no_al_top_rerankeado"
    if rerank_rank < rrf_rank:
        return "mejoro_con_reranker"
    if rerank_rank > rrf_rank:
        return "empeoro_con_reranker"
    return "se_mantuvo_con_reranker"


def _expected_rank(item: dict[str, Any], results: list[dict[str, Any]]) -> int | None:
    expected_chunks = set(item.get("expected_chunk_ids") or [])
    expected_source = item.get("expected_source_file")
    for result in results:
        if expected_chunks and result.get("chunk_id") in expected_chunks:
            return int(result.get("rank") or 0)
        if expected_source and result.get("source_file") == expected_source:
            return int(result.get("rank") or 0)
    return None
