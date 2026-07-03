from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Callable

from src.indexing.bm25.tokenizer import SpanishBM25Tokenizer

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RerankerConfig:
    model_name: str = "BAAI/bge-reranker-v2-m3"
    max_length: int = 1024
    batch_size: int = 2
    use_fp16: bool = True
    device: str = "auto"


class BaseReranker:
    def rerank(self, query: str, results: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        raise NotImplementedError


class BGEReranker(BaseReranker):
    """Local cross-encoder reranker powered by FlagEmbedding."""

    _model_cache: dict[tuple[str, bool, str, int, int], Any] = {}

    def __init__(
        self,
        config: RerankerConfig | None = None,
        *,
        model_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.config = config or RerankerConfig()
        self.device = _detect_device(self.config.device)
        self.use_fp16 = bool(self.config.use_fp16 and self.device.startswith("cuda"))
        self._model_factory = model_factory
        self._model = self._load_model()

    def rerank(self, query: str, results: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        if top_k <= 0 or not results:
            return []
        candidates = results[:]
        pairs = [(query, _chunk_text(result)) for result in candidates]
        start = time.perf_counter()
        try:
            scores = self._compute_scores(pairs)
        except Exception:
            if not self.use_fp16:
                raise
            logger.warning("Fallo el reranking con FP16; reintentando en FP32.", exc_info=True)
            self.use_fp16 = False
            self._model = self._load_model()
            scores = self._compute_scores(pairs)
        if len(scores) != len(candidates):
            raise RuntimeError(f"El reranker devolvio {len(scores)} scores para {len(candidates)} candidatos.")
        elapsed = time.perf_counter() - start
        logger.info(
            "Reranking local completado model=%s device=%s fp16=%s candidatos=%s tiempo=%.4fs",
            self.config.model_name,
            self.device,
            self.use_fp16,
            len(candidates),
            elapsed,
        )
        scored = []
        for index, (result, score) in enumerate(zip(candidates, scores)):
            reranked = _reranked_result(result, float(score))
            rrf_score = float((result.get("fusion") or {}).get("rrf_score") or result.get("score") or 0.0)
            scored.append((float(score), rrf_score, index, reranked))
        ordered = [item for *_unused, item in sorted(scored, key=lambda row: (-row[0], -row[1], row[2]))]
        return _with_sequential_ranks(ordered[:top_k])

    def _load_model(self) -> Any:
        cache_key = (self.config.model_name, self.use_fp16, self.device, self.config.max_length, self.config.batch_size)
        if cache_key in self._model_cache:
            return self._model_cache[cache_key]
        factory = self._model_factory or _flag_reranker_factory
        try:
            model = _call_model_factory(factory, self.config, self.use_fp16, self.device)
            _patch_tokenizer_compat(model)
            _patch_fast_pair_scoring(model)
        except Exception:
            if self.use_fp16:
                logger.warning("No se pudo cargar el reranker con FP16; reintentando en FP32.", exc_info=True)
                self.use_fp16 = False
                cache_key = (self.config.model_name, False, self.device, self.config.max_length, self.config.batch_size)
                model = _call_model_factory(factory, self.config, False, self.device)
                _patch_tokenizer_compat(model)
                _patch_fast_pair_scoring(model)
            else:
                raise
        self._model_cache[cache_key] = model
        logger.info(
            "Reranker cargado model=%s device=%s fp16=%s",
            self.config.model_name,
            self.device,
            self.use_fp16,
        )
        return model

    def _compute_scores(self, pairs: list[tuple[str, str]]) -> list[float]:
        try:
            raw_scores = self._model.compute_score(
                pairs,
                batch_size=self.config.batch_size,
                max_length=self.config.max_length,
                normalize=True,
            )
        except TypeError:
            raw_scores = self._model.compute_score(pairs, batch_size=self.config.batch_size, normalize=True)
        if isinstance(raw_scores, (int, float)):
            return [float(raw_scores)]
        return [float(score) for score in raw_scores]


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


def _flag_reranker_factory(
    model_name: str,
    use_fp16: bool,
    device: str = "auto",
    batch_size: int = 2,
    max_length: int = 1024,
) -> Any:
    try:
        from FlagEmbedding import FlagReranker
    except ImportError as exc:
        raise RuntimeError(
            "Falta la dependencia FlagEmbedding. Instala el proyecto con 'pip install -r requirements.txt'."
        ) from exc
    return FlagReranker(
        model_name,
        use_fp16=use_fp16,
        devices=device,
        batch_size=batch_size,
        max_length=max_length,
        normalize=True,
    )


def _call_model_factory(factory: Callable[..., Any], config: RerankerConfig, use_fp16: bool, device: str) -> Any:
    try:
        return factory(config.model_name, use_fp16, device, config.batch_size, config.max_length)
    except TypeError as exc:
        try:
            return factory(config.model_name, use_fp16)
        except TypeError:
            raise exc


def _patch_tokenizer_compat(model: Any) -> None:
    tokenizer = getattr(model, "tokenizer", None)
    if tokenizer is None or hasattr(tokenizer, "prepare_for_model"):
        return
    if not hasattr(tokenizer, "build_inputs_with_special_tokens"):
        return

    def prepare_for_model(
        ids: list[int],
        pair_ids: list[int] | None = None,
        *,
        truncation: str | bool | None = None,
        max_length: int | None = None,
        padding: bool | str = False,
        **_kwargs: Any,
    ) -> dict[str, Any]:
        first = list(ids)
        second = list(pair_ids or [])
        if max_length is not None and max_length > 0:
            first, second = _truncate_pair_for_model(tokenizer, first, second, max_length, truncation)
        input_ids = tokenizer.build_inputs_with_special_tokens(first, second or None)
        output: dict[str, Any] = {"input_ids": input_ids}
        if hasattr(tokenizer, "create_token_type_ids_from_sequences"):
            token_type_ids = tokenizer.create_token_type_ids_from_sequences(first, second or None)
            if len(token_type_ids) == len(input_ids):
                output["token_type_ids"] = token_type_ids
        return output

    setattr(tokenizer, "prepare_for_model", prepare_for_model)
    logger.info("Aplicada compatibilidad prepare_for_model al tokenizer %s.", tokenizer.__class__.__name__)


def _patch_fast_pair_scoring(model: Any) -> None:
    if not all(hasattr(model, attr) for attr in ("tokenizer", "model", "target_devices")):
        return

    def compute_score_single_gpu(
        sentence_pairs: list[tuple[str, str]] | tuple[str, str],
        batch_size: int | None = None,
        query_max_length: int | None = None,
        max_length: int | None = None,
        normalize: bool | None = None,
        device: str | None = None,
        **kwargs: Any,
    ) -> list[float]:
        import torch

        if not sentence_pairs:
            return []
        if isinstance(sentence_pairs[0], str):
            pairs = [sentence_pairs]  # type: ignore[list-item]
        else:
            pairs = list(sentence_pairs)  # type: ignore[arg-type]
        batch_size = int(batch_size or getattr(model, "batch_size", 2) or 2)
        max_length = int(max_length or getattr(model, "max_length", 1024) or 1024)
        if normalize is None:
            normalize = bool(getattr(model, "normalize", False))
        target_device = device or model.target_devices[0]
        if target_device == "cuda":
            target_device = "cuda:0"
        if target_device == "cpu":
            model.use_fp16 = False
        if bool(getattr(model, "use_fp16", False)) and str(target_device).startswith("cuda"):
            model.model.half()
        model.model.to(target_device)
        model.model.eval()

        indexed_pairs = sorted(enumerate(pairs), key=lambda item: -(len(item[1][0]) + len(item[1][1])))
        scored: list[tuple[int, float]] = []
        index = 0
        with torch.no_grad():
            while index < len(indexed_pairs):
                current_batch_size = min(batch_size, len(indexed_pairs) - index)
                while True:
                    batch = indexed_pairs[index : index + current_batch_size]
                    queries = [pair[0] for _original_index, pair in batch]
                    passages = [pair[1] for _original_index, pair in batch]
                    try:
                        inputs = model.tokenizer(
                            queries,
                            passages,
                            padding=True,
                            truncation="only_second",
                            max_length=max_length,
                            return_tensors="pt",
                            **kwargs,
                        ).to(target_device)
                        logits = model.model(**inputs, return_dict=True).logits.view(-1).float()
                        batch_scores = logits.detach().cpu().tolist()
                        scored.extend((original_index, float(score)) for (original_index, _pair), score in zip(batch, batch_scores))
                        break
                    except (RuntimeError, torch.cuda.OutOfMemoryError):
                        if not str(target_device).startswith("cuda") or current_batch_size <= 1:
                            raise
                        torch.cuda.empty_cache()
                        current_batch_size = max(1, current_batch_size * 3 // 4)
                index += current_batch_size

        ordered_scores = [score for _index, score in sorted(scored, key=lambda item: item[0])]
        if normalize:
            ordered_scores = [_sigmoid(score) for score in ordered_scores]
        return ordered_scores

    model.compute_score_single_gpu = compute_score_single_gpu
    logger.info("Aplicada tokenizacion pareada rapida al reranker %s.", model.__class__.__name__)


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def _truncate_pair_for_model(
    tokenizer: Any,
    first: list[int],
    second: list[int],
    max_length: int,
    truncation: str | bool | None,
) -> tuple[list[int], list[int]]:
    specials = tokenizer.num_special_tokens_to_add(pair=bool(second)) if hasattr(tokenizer, "num_special_tokens_to_add") else 3
    overflow = len(first) + len(second) + int(specials) - max_length
    if overflow <= 0:
        return first, second
    if truncation in {"only_second", True} and second:
        remove = min(overflow, len(second))
        second = second[:-remove] if remove else second
        overflow -= remove
    if overflow > 0:
        first = first[:-overflow] if overflow < len(first) else []
    return first, second


def _detect_device(requested_device: str = "auto") -> str:
    requested = (requested_device or "auto").strip().lower()
    try:
        import torch

        cuda_available = torch.cuda.is_available()
        if requested in {"auto", "cuda", "gpu"}:
            if cuda_available:
                return "cuda:0"
            if requested == "auto":
                return "cpu"
            raise RuntimeError("RERANKER_DEVICE pide CUDA, pero torch.cuda.is_available() es False.")
        if requested.startswith("cuda"):
            if not cuda_available:
                raise RuntimeError("RERANKER_DEVICE pide CUDA, pero torch.cuda.is_available() es False.")
            return requested
        return requested
    except RuntimeError:
        raise
    except Exception:
        logger.debug("No se pudo detectar CUDA con torch; usando CPU.", exc_info=True)
    return "cpu"


def _chunk_text(result: dict[str, Any]) -> str:
    metadata = result.get("metadata") or {}
    section_path = metadata.get("section_path") or []
    section = " > ".join(str(part) for part in section_path if str(part).strip())
    return "\n".join(
        [
            f"Documento: {result.get('source_file') or metadata.get('source_file') or ''}".strip(),
            f"Seccion: {section}".strip(),
            "",
            str(result.get("content") or ""),
        ]
    ).strip()


def _reranked_result(result: dict[str, Any], reranker_score: float, method: str = "bge-reranker-v2-m3") -> dict[str, Any]:
    reranked = dict(result)
    metadata = dict(result.get("metadata") or {})
    fusion = dict(result.get("fusion") or {})
    rrf_score = float(fusion.get("rrf_score") or result.get("score") or 0.0)
    reranked["metadata"] = metadata
    reranked["fusion"] = fusion
    reranked["rrf_score"] = rrf_score
    reranked["bm25_rank"] = fusion.get("bm25_rank")
    reranked["embedding_rank"] = fusion.get("embedding_rank")
    reranked["bm25_score"] = fusion.get("bm25_score")
    reranked["embedding_score"] = fusion.get("embedding_score")
    reranked["reranker_score"] = reranker_score
    reranked["score"] = reranker_score
    reranked["retriever"] = "hybrid_rrf_reranked"
    reranked["rerank"] = {
        "method": method,
        "original_rank": result.get("rank"),
        "original_score": result.get("score"),
        "rrf_score": rrf_score,
        "reranker_score": reranker_score,
    }
    return reranked


def _lexical_score(query_tokens: list[str], query_set: set[str], content_tokens: list[str]) -> float:
    if not query_set or not content_tokens:
        return 0.0
    content_set = set(content_tokens)
    matched_unique = query_set & content_set
    recall = len(matched_unique) / len(query_set)
    ordered_matches = sum(1 for token in query_tokens if token in content_set) / max(1, len(query_tokens))
    density = min(1.0, sum(1 for token in content_tokens if token in query_set) / max(4, len(query_tokens)))
    return min(1.0, 0.65 * recall + 0.25 * ordered_matches + 0.10 * density)


def _section_score(query_set: set[str], section_tokens: list[str]) -> float:
    if not query_set or not section_tokens:
        return 0.0
    section_set = set(section_tokens)
    return len(query_set & section_set) / len(query_set)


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
    if not bigrams:
        return 0.0
    return min(1.0, sum(1 for bigram in bigrams if bigram in haystack) / len(bigrams))


def _length_score(content: str) -> float:
    word_count = len(content.split())
    if word_count <= 0:
        return 0.0
    center = 180.0
    spread = 130.0
    return float(math.exp(-((word_count - center) ** 2) / (2 * spread**2)))


def _with_sequential_ranks(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for rank, result in enumerate(results, start=1):
        result["rank"] = rank
    return results
