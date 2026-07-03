from __future__ import annotations

from typing import Any


def fuse_rankings(
    rankings: list[list[dict[str, Any]]],
    weights: dict[str, float],
    rrf_k: int = 60,
    final_top_k: int = 10,
) -> list[dict[str, Any]]:
    if rrf_k <= 0:
        raise ValueError("rrf_k debe ser mayor que 0.")
    fused: dict[str, dict[str, Any]] = {}
    for ranking in rankings:
        for fallback_rank, result in enumerate(ranking, start=1):
            chunk_id = result.get("chunk_id")
            if not chunk_id:
                continue
            retriever = str(result.get("retriever") or "unknown")
            rank = int(result.get("rank") or fallback_rank)
            contribution = weights.get(retriever, 1.0) / (rrf_k + rank)
            current = fused.setdefault(chunk_id, _base_result(result))
            current["score"] += contribution
            current["fusion"]["rrf_score"] = current["score"]
            if retriever not in current["fusion"]["matched_retrievers"]:
                current["fusion"]["matched_retrievers"].append(retriever)
            current["fusion"][f"{retriever}_rank"] = rank
            current["fusion"][f"{retriever}_score"] = result.get("score")
            if _prefer_result(result, current):
                _copy_payload(current, result)
    ordered = sorted(fused.values(), key=lambda item: item["score"], reverse=True)
    for rank, result in enumerate(ordered[:final_top_k], start=1):
        result["rank"] = rank
        result["fusion"]["rrf_score"] = result["score"]
        result["fusion"]["matched_retrievers"] = sorted(result["fusion"]["matched_retrievers"])
    return ordered[:final_top_k]


def _base_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "chunk_id": result.get("chunk_id"),
        "document_id": result.get("document_id"),
        "source_file": result.get("source_file"),
        "content": result.get("content") or "",
        "score": 0.0,
        "rank": 0,
        "retriever": "hybrid_rrf",
        "metadata": result.get("metadata") or {},
        "fusion": {"rrf_score": 0.0, "matched_retrievers": []},
    }


def _prefer_result(candidate: dict[str, Any], current: dict[str, Any]) -> bool:
    candidate_content = candidate.get("content") or ""
    current_content = current.get("content") or ""
    if candidate.get("retriever") == "embedding" and len(candidate_content) >= len(current_content):
        return True
    return not current_content and bool(candidate_content)


def _copy_payload(target: dict[str, Any], source: dict[str, Any]) -> None:
    target["document_id"] = source.get("document_id")
    target["source_file"] = source.get("source_file")
    target["content"] = source.get("content") or ""
    target["metadata"] = source.get("metadata") or {}
