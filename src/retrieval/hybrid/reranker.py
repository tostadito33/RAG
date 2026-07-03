from __future__ import annotations

import json
import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.indexing.bm25.tokenizer import SpanishBM25Tokenizer

logger = logging.getLogger(__name__)

JinaTransport = Callable[[str, dict[str, str], dict[str, Any], float], dict[str, Any]]


@dataclass(frozen=True)
class JinaRerankerConfig:
    api_key: str
    model_name: str = "jina-reranker-v3"
    api_url: str = "https://api.jina.ai/v1/rerank"
    timeout_seconds: float = 60.0


class BaseReranker:
    def rerank(self, query: str, results: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        raise NotImplementedError


class JinaReranker(BaseReranker):
    """Remote reranker backed by Jina's authenticated rerank API."""

    def __init__(self, config: JinaRerankerConfig, *, transport: JinaTransport | None = None) -> None:
        if not config.api_key.strip():
            raise ValueError("Falta JINA_API_KEY para usar el reranker de Jina.")
        if not config.model_name.strip():
            raise ValueError("RERANKER_MODEL no puede estar vacio.")
        if not config.api_url.strip():
            raise ValueError("RERANKER_API_URL no puede estar vacia.")
        if config.timeout_seconds <= 0:
            raise ValueError("RERANKER_TIMEOUT_SECONDS debe ser mayor que 0.")
        self.config = config
        self._transport = transport or _post_json

    def rerank(self, query: str, results: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            raise ValueError("La query no puede estar vacia.")
        if top_k <= 0 or not results:
            return []

        candidates = list(results)
        payload = {
            "model": self.config.model_name,
            "query": query,
            "documents": [_chunk_text(result) for result in candidates],
            "top_n": min(top_k, len(candidates)),
            "return_documents": False,
        }
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "RAG-Ngrok-Final/1.0 (Python urllib; contact: duartefernandezpineiro@gmail.com)",
        }
        start = time.perf_counter()
        response = self._transport(self.config.api_url, headers, payload, self.config.timeout_seconds)
        ranked_items = _parse_jina_results(response, len(candidates))
        logger.info(
            "Reranking Jina completado model=%s candidatos=%s devueltos=%s tiempo=%.4fs",
            self.config.model_name,
            len(candidates),
            len(ranked_items),
            time.perf_counter() - start,
        )
        reranked = [
            _reranked_result(candidates[index], score, method=f"jina:{self.config.model_name}")
            for index, score in ranked_items[:top_k]
        ]
        return _with_sequential_ranks(reranked)


class DeterministicReranker(BaseReranker):
    """Small deterministic reranker kept for tests and offline diagnostics."""

    def __init__(
        self,
        *,
        prior_weight: float = 0.35,
        lexical_weight: float = 0.45,
        section_weight: float = 0.12,
        phrase_weight: float = 0.05,
        length_weight: float = 0.03,
    ) -> None:
        self.prior_weight = prior_weight
        self.lexical_weight = lexical_weight
        self.section_weight = section_weight
        self.phrase_weight = phrase_weight
        self.length_weight = length_weight
        self.tokenizer = SpanishBM25Tokenizer(normalize_accents=True, use_stopwords=True)

    def rerank(self, query: str, results: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        if top_k <= 0 or not results:
            return []
        query_tokens = self.tokenizer.tokenize(query)
        query_set = set(query_tokens)
        if not query_set:
            return _with_sequential_ranks(results[:top_k])
        max_prior = max(float(result.get("score") or 0.0) for result in results) or 1.0
        scored = []
        for index, result in enumerate(results):
            content = str(result.get("content") or "")
            metadata = result.get("metadata") or {}
            section_text = " ".join(str(part) for part in metadata.get("section_path") or [])
            prior_score = float(result.get("score") or 0.0) / max_prior
            lexical_score = _lexical_score(query_tokens, query_set, self.tokenizer.tokenize(content))
            section_score = _section_score(query_set, self.tokenizer.tokenize(section_text))
            phrase_score = _phrase_score(query, content, section_text)
            length_score = _length_score(content)
            final_score = (
                self.prior_weight * prior_score
                + self.lexical_weight * lexical_score
                + self.section_weight * section_score
                + self.phrase_weight * phrase_score
                + self.length_weight * length_score
            )
            reranked = _reranked_result(result, final_score, method="deterministic_v1")
            reranked["rerank"].update(
                {
                    "prior_score": round(prior_score, 6),
                    "lexical_score": round(lexical_score, 6),
                    "section_score": round(section_score, 6),
                    "phrase_score": round(phrase_score, 6),
                    "length_score": round(length_score, 6),
                }
            )
            scored.append((final_score, lexical_score, index, reranked))
        ordered = [item for *_unused, item in sorted(scored, key=lambda row: (-row[0], -row[1], row[2]))]
        return _with_sequential_ranks(ordered[:top_k])


def _post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    request = Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers=headers, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Jina Reranker API devolvio HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"No se pudo conectar con Jina Reranker API: {exc}") from exc
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Jina Reranker API devolvio una respuesta JSON invalida.") from exc
    if not isinstance(parsed, dict):
        raise RuntimeError("Jina Reranker API devolvio un formato inesperado.")
    return parsed


def _parse_jina_results(response: dict[str, Any], candidate_count: int) -> list[tuple[int, float]]:
    raw_results = response.get("results")
    if not isinstance(raw_results, list):
        raise RuntimeError("Jina Reranker API no devolvio una lista 'results'.")
    if candidate_count > 0 and not raw_results:
        raise RuntimeError("Jina Reranker API devolvio una lista 'results' vacia.")
    parsed: list[tuple[int, float]] = []
    seen_indexes: set[int] = set()
    for item in raw_results:
        if not isinstance(item, dict):
            raise RuntimeError("Jina Reranker API devolvio un resultado invalido.")
        index = item.get("index")
        score = item.get("relevance_score")
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < candidate_count:
            raise RuntimeError(f"Jina Reranker API devolvio un indice fuera de rango: {index!r}.")
        if index in seen_indexes:
            raise RuntimeError(f"Jina Reranker API devolvio un indice duplicado: {index}.")
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(float(score)):
            raise RuntimeError(f"Jina Reranker API devolvio un score invalido para el indice {index}.")
        seen_indexes.add(index)
        parsed.append((index, float(score)))
    return sorted(parsed, key=lambda item: -item[1])


def _chunk_text(result: dict[str, Any]) -> str:
    metadata = result.get("metadata") or {}
    section = " > ".join(str(part) for part in metadata.get("section_path") or [] if str(part).strip())
    return "\n".join(
        [
            f"Documento: {result.get('source_file') or metadata.get('source_file') or ''}".strip(),
            f"Seccion: {section}".strip(),
            "",
            str(result.get("content") or ""),
        ]
    ).strip()


def _reranked_result(result: dict[str, Any], reranker_score: float, method: str) -> dict[str, Any]:
    reranked = dict(result)
    metadata = dict(result.get("metadata") or {})
    fusion = dict(result.get("fusion") or {})
    rrf_score = float(fusion.get("rrf_score") or result.get("score") or 0.0)
    reranked.update(
        {
            "metadata": metadata,
            "fusion": fusion,
            "rrf_score": rrf_score,
            "bm25_rank": fusion.get("bm25_rank"),
            "embedding_rank": fusion.get("embedding_rank"),
            "bm25_score": fusion.get("bm25_score"),
            "embedding_score": fusion.get("embedding_score"),
            "reranker_score": reranker_score,
            "score": reranker_score,
            "retriever": "hybrid_rrf_reranked",
            "rerank": {
                "method": method,
                "original_rank": result.get("rank"),
                "original_score": result.get("score"),
                "rrf_score": rrf_score,
                "reranker_score": reranker_score,
            },
        }
    )
    return reranked


def _lexical_score(query_tokens: list[str], query_set: set[str], content_tokens: list[str]) -> float:
    if not query_set or not content_tokens:
        return 0.0
    content_set = set(content_tokens)
    recall = len(query_set & content_set) / len(query_set)
    ordered_matches = sum(1 for token in query_tokens if token in content_set) / max(1, len(query_tokens))
    density = min(1.0, sum(1 for token in content_tokens if token in query_set) / max(4, len(query_tokens)))
    return min(1.0, 0.65 * recall + 0.25 * ordered_matches + 0.10 * density)


def _section_score(query_set: set[str], section_tokens: list[str]) -> float:
    return len(query_set & set(section_tokens)) / len(query_set) if query_set and section_tokens else 0.0


def _phrase_score(query: str, content: str, section_text: str) -> float:
    normalized_query = " ".join(query.lower().split())
    if len(normalized_query) < 8:
        return 0.0
    haystack = " ".join(f"{section_text} {content}".lower().split())
    if normalized_query in haystack:
        return 1.0
    query_words = normalized_query.split()
    if len(query_words) < 3:
        return 0.0
    bigrams = [" ".join(query_words[index : index + 2]) for index in range(len(query_words) - 1)]
    return min(1.0, sum(1 for bigram in bigrams if bigram in haystack) / len(bigrams)) if bigrams else 0.0


def _length_score(content: str) -> float:
    word_count = len(content.split())
    return float(math.exp(-((word_count - 180.0) ** 2) / (2 * 130.0**2))) if word_count > 0 else 0.0


def _with_sequential_ranks(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for rank, result in enumerate(results, start=1):
        result["rank"] = rank
    return results
