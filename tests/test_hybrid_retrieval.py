from __future__ import annotations

import unittest

from src.retrieval.hybrid.diagnostics import evaluate_results
from src.retrieval.hybrid.filters import add_security_pre_filter, apply_post_filters
from src.retrieval.hybrid.reranker import BGEReranker, DeterministicReranker, RerankerConfig
from src.retrieval.hybrid.rrf import fuse_rankings


class HybridRetrievalTests(unittest.TestCase):
    def test_rrf_promotes_chunk_present_in_both_rankings(self) -> None:
        bm25 = [_result("a", "bm25", 1, 20), _result("shared", "bm25", 2, 10), _result("b", "bm25", 3, 5)]
        embedding = [_result("shared", "embedding", 1, 0.9), _result("c", "embedding", 2, 0.8)]

        fused = fuse_rankings([bm25, embedding], weights={"bm25": 1.0, "embedding": 1.0}, rrf_k=60, final_top_k=5)

        self.assertEqual(fused[0]["chunk_id"], "shared")
        self.assertEqual(fused[0]["retriever"], "hybrid_rrf")
        self.assertEqual(fused[0]["fusion"]["bm25_rank"], 2)
        self.assertEqual(fused[0]["fusion"]["embedding_rank"], 1)
        self.assertIn("fusion", fused[0])

    def test_rrf_keeps_single_retriever_results_and_does_not_sum_raw_scores(self) -> None:
        bm25 = [_result("bm25_only", "bm25", 1, 9999)]
        embedding = [_result("emb_only", "embedding", 1, 0.1)]

        fused = fuse_rankings([bm25, embedding], weights={"bm25": 1.0, "embedding": 1.0}, rrf_k=60, final_top_k=5)

        self.assertEqual({item["chunk_id"] for item in fused}, {"bm25_only", "emb_only"})
        self.assertLess(fused[0]["score"], 1)

    def test_filters_apply_security_and_metadata(self) -> None:
        results = [
            _result("a", "hybrid_rrf", 1, 0.1, security_level_id=3, source_file="a.pdf"),
            _result("b", "hybrid_rrf", 2, 0.1, security_level_id=4, source_file="b.pdf"),
        ]

        filtered = apply_post_filters(results, {"source_file": "a.pdf"}, max_security_level=3)

        self.assertEqual([item["chunk_id"] for item in filtered], ["a"])

    def test_eval_metrics_hit_and_mrr(self) -> None:
        dataset = [
            {"id": "Q1", "query": "uno", "expected_chunk_ids": ["c2"]},
            {"id": "Q2", "query": "dos", "expected_source_file": "doc.pdf"},
        ]

        def search(_query):
            return [
                _result("c1", "hybrid_rrf", 1, 0.1, source_file="other.pdf"),
                _result("c2", "hybrid_rrf", 2, 0.1, source_file="doc.pdf"),
            ]

        metrics = evaluate_results(dataset, search, top_k=10)

        self.assertEqual(metrics["num_questions"], 2)
        self.assertEqual(metrics["hit@3"], 1.0)
        self.assertAlmostEqual(metrics["MRR"], 0.5)

    def test_deterministic_reranker_promotes_query_evidence(self) -> None:
        results = [
            {
                **_result("generic", "hybrid_rrf", 1, 1.0),
                "content": "Contenido general del contrato sin detalles sobre plazos ni renovacion.",
            },
            {
                **_result("renewal", "hybrid_rrf", 2, 0.5),
                "content": "La renovacion del contrato de mantenimiento sera anual y se comunicara por escrito.",
                "metadata": {"section_path": ["Contrato", "Renovacion"], "security_level_id": 3},
            },
        ]

        reranked = DeterministicReranker().rerank("renovacion contrato mantenimiento anual", results, top_k=2)

        self.assertEqual(reranked[0]["chunk_id"], "renewal")
        self.assertEqual(reranked[0]["retriever"], "hybrid_rrf_reranked")
        self.assertEqual(reranked[0]["rank"], 1)
        self.assertIn("rerank", reranked[0])
        self.assertGreater(reranked[0]["rerank"]["lexical_score"], reranked[1]["rerank"]["lexical_score"])

    def test_security_pre_filter_rejects_unknown_or_higher_levels(self) -> None:
        filters = add_security_pre_filter({}, max_security_level=3)
        results = [
            _result("allowed", "hybrid_rrf", 1, 0.1, security_level_id=2),
            _result("too_high", "hybrid_rrf", 2, 0.1, security_level_id=4),
            {**_result("unknown", "hybrid_rrf", 3, 0.1), "metadata": {"section_path": ["Doc"]}},
        ]

        filtered = apply_post_filters(results, filters, max_security_level=3)

        self.assertEqual([item["chunk_id"] for item in filtered], ["allowed"])

    def test_bge_reranker_orders_by_model_score_and_preserves_traceability(self) -> None:
        BGEReranker._model_cache.clear()
        reranker = BGEReranker(
            RerankerConfig(model_name="fake-model", use_fp16=False),
            model_factory=lambda _model, _fp16: _FakeReranker([0.1, 0.9]),
        )
        results = [
            {**_result("a", "hybrid_rrf", 1, 0.5), "fusion": {"rrf_score": 0.5, "bm25_rank": 1}},
            {**_result("b", "hybrid_rrf", 2, 0.4), "fusion": {"rrf_score": 0.4, "embedding_rank": 1}},
        ]

        reranked = reranker.rerank("contrato mantenimiento", results, top_k=2)

        self.assertEqual([item["chunk_id"] for item in reranked], ["b", "a"])
        self.assertEqual(reranked[0]["retriever"], "hybrid_rrf_reranked")
        self.assertEqual(reranked[0]["reranker_score"], 0.9)
        self.assertEqual(reranked[0]["rrf_score"], 0.4)
        self.assertEqual(reranked[0]["embedding_rank"], 1)
        self.assertIn("metadata", reranked[0])

    def test_bge_reranker_model_is_cached(self) -> None:
        BGEReranker._model_cache.clear()
        calls = {"count": 0}

        def factory(_model: str, _fp16: bool) -> _FakeReranker:
            calls["count"] += 1
            return _FakeReranker([1.0])

        BGEReranker(RerankerConfig(model_name="cached-fake", use_fp16=False), model_factory=factory)
        BGEReranker(RerankerConfig(model_name="cached-fake", use_fp16=False), model_factory=factory)

        self.assertEqual(calls["count"], 1)

    def test_bge_reranker_patches_tokenizer_without_prepare_for_model(self) -> None:
        BGEReranker._model_cache.clear()
        reranker = BGEReranker(
            RerankerConfig(model_name="compat-fake", use_fp16=False),
            model_factory=lambda _model, _fp16: _FakeFlagEmbeddingModelWithoutPrepare(),
        )

        reranked = reranker.rerank("renovacion contrato", [_result("a", "hybrid_rrf", 1, 0.5)], top_k=1)

        self.assertEqual(reranked[0]["chunk_id"], "a")
        self.assertEqual(reranked[0]["reranker_score"], 0.7)


def _result(
    chunk_id: str,
    retriever: str,
    rank: int,
    score: float,
    security_level_id: int = 3,
    source_file: str = "doc.pdf",
) -> dict:
    return {
        "chunk_id": chunk_id,
        "document_id": "doc",
        "source_file": source_file,
        "content": f"Contenido {chunk_id}",
        "score": score,
        "rank": rank,
        "retriever": retriever,
        "metadata": {
            "pages": [1],
            "section_path": ["Doc"],
            "security_level": "D",
            "security_level_id": security_level_id,
            "chunking_version": "1.0",
        },
    }


class _FakeReranker:
    def __init__(self, scores: list[float]) -> None:
        self.scores = scores

    def compute_score(self, pairs, **_kwargs):
        return self.scores[: len(pairs)]


class _FakeFlagEmbeddingModelWithoutPrepare:
    def __init__(self) -> None:
        self.tokenizer = _FakeTokenizerWithoutPrepare()

    def compute_score(self, pairs, **_kwargs):
        item = self.tokenizer.prepare_for_model([1, 2], [3, 4], truncation="only_second", max_length=6)
        self.tokenizer.pad([item], padding=True, return_tensors="pt")
        return [0.7 for _pair in pairs]


class _FakeTokenizerWithoutPrepare:
    def build_inputs_with_special_tokens(self, first, second=None):
        return [0, *first, 2, *(second or []), 2]

    def create_token_type_ids_from_sequences(self, first, second=None):
        return [0] * len(self.build_inputs_with_special_tokens(first, second))

    def num_special_tokens_to_add(self, pair=False):
        return 3 if pair else 2

    def pad(self, items, **_kwargs):
        return items


if __name__ == "__main__":
    unittest.main()
