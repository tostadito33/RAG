from __future__ import annotations

import json
from typing import Any


def format_json(results: list[dict[str, Any]], show_fusion_details: bool = True) -> str:
    if show_fusion_details:
        return json.dumps(results, ensure_ascii=False, indent=2)
    trimmed = []
    for result in results:
        item = dict(result)
        item.pop("fusion", None)
        trimmed.append(item)
    return json.dumps(trimmed, ensure_ascii=False, indent=2)


def format_pretty(results: list[dict[str, Any]], show_fusion_details: bool = True) -> str:
    lines: list[str] = []
    for result in results:
        metadata = result.get("metadata") or {}
        fusion = result.get("fusion") or {}
        lines.append(f"{result.get('rank')}. {result.get('chunk_id')} | {result.get('source_file')} | score={result.get('score'):.5f}")
        lines.append(f"   paginas={metadata.get('pages')} seccion={' > '.join(str(x) for x in metadata.get('section_path') or [])}")
        if show_fusion_details:
            lines.append(
                "   fusion="
                f"bm25_rank={fusion.get('bm25_rank')} emb_rank={fusion.get('embedding_rank')} "
                f"bm25_score={fusion.get('bm25_score')} emb_score={fusion.get('embedding_score')} "
                f"rrf_score={fusion.get('rrf_score')}"
            )
            rerank = result.get("rerank") or {}
            if rerank:
                lines.append(f"   rerank=model={rerank.get('method')} reranker_score={rerank.get('reranker_score')}")
        preview = " ".join(str(result.get("content") or "").split())[:260]
        lines.append(f"   {preview}")
    return "\n".join(lines)


def format_chunks(results: list[dict[str, Any]], show_fusion_details: bool = False) -> str:
    lines: list[str] = []
    for result in results:
        metadata = result.get("metadata") or {}
        fusion = result.get("fusion") or {}
        lines.append(f"[{result.get('rank')}] {result.get('chunk_id')} | {result.get('source_file')}")
        lines.append(f"paginas={metadata.get('pages')} seccion={' > '.join(str(x) for x in metadata.get('section_path') or [])}")
        if show_fusion_details:
            lines.append(
                "fusion="
                f"bm25_rank={fusion.get('bm25_rank')} embedding_rank={fusion.get('embedding_rank')} "
                f"rrf_score={fusion.get('rrf_score')} reranker_score={result.get('reranker_score')}"
            )
        lines.append(str(result.get("content") or "").strip())
        lines.append("")
    return "\n---\n".join(lines).strip()


def format_compare(title: str, results: list[dict[str, Any]]) -> str:
    lines = [title]
    for result in results:
        metadata = result.get("metadata") or {}
        preview = " ".join(str(result.get("content") or "").split())[:160]
        lines.append(f"{result.get('rank')}. {result.get('chunk_id')} | {result.get('source_file')} | score={result.get('score')}")
        fusion = result.get("fusion") or {}
        if fusion or result.get("reranker_score") is not None:
            lines.append(
                "   fusion="
                f"bm25_rank={fusion.get('bm25_rank')} embedding_rank={fusion.get('embedding_rank')} "
                f"rrf_score={fusion.get('rrf_score')} reranker_score={result.get('reranker_score')}"
            )
        lines.append(f"   paginas={metadata.get('pages')} seccion={' > '.join(str(x) for x in metadata.get('section_path') or [])}")
        lines.append(f"   {preview}")
    return "\n".join(lines)
