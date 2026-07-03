from __future__ import annotations

import unittest
from unittest.mock import patch

from src.retrieval.hybrid.config import _reranker_model_env
from src.retrieval.hybrid.diagnostics import evaluate_results
from src.retrieval.hybrid.filters import add_security_pre_filter, apply_post_filters
from src.retrieval.hybrid.reranker import DeterministicReranker, JinaReranker, JinaRerankerConfig
from src.retrieval.hybrid.rrf import fuse_rankings


class HybridRetrievalTests(unittest.TestCase):
    def test_legacy_bge_model_is_migrated_to_jina(self) -> None:
        with patch.dict("os.environ", {"RERANKER_MODEL": "BAAI/bge-reranker-v2-m3"}):
            self.assertEqual(_reranker_model_env(), "jina-reranker-v3")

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

    def test_jina_reranker_sends_request_and_preserves_traceability(self) -> None:
        captured = {}

        def transport(url, headers, payload, timeout):
            captured.update(url=url, headers=headers, payload=payload, timeout=timeout)
            return {
                "results": [
                    {"index": 1, "relevance_score": 0.9},
                    {"index": 0, "relevance_score": 0.1},
                ]
            }

        reranker = JinaReranker(
            JinaRerankerConfig(api_key="jina_test", model_name="jina-reranker-v3", timeout_seconds=12),
            transport=transport,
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
        self.assertEqual(reranked[0]["rerank"]["method"], "jina:jina-reranker-v3")
        self.assertEqual(captured["url"], "https://api.jina.ai/v1/rerank")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer jina_test")
        self.assertEqual(captured["payload"]["query"], "contrato mantenimiento")
        self.assertEqual(captured["payload"]["top_n"], 2)
        self.assertEqual(len(captured["payload"]["documents"]), 2)
        self.assertEqual(captured["timeout"], 12)

    def test_jina_reranker_requires_api_key(self) -> None:
        with self.assertRaisesRegex(ValueError, "JINA_API_KEY"):
            JinaReranker(JinaRerankerConfig(api_key=""))

    def test_jina_reranker_rejects_out_of_range_index(self) -> None:
        reranker = JinaReranker(
            JinaRerankerConfig(api_key="jina_test"),
            transport=lambda *_args: {"results": [{"index": 4, "relevance_score": 0.7}]},
        )
        with self.assertRaisesRegex(RuntimeError, "fuera de rango"):
            reranker.rerank("renovacion contrato", [_result("a", "hybrid_rrf", 1, 0.5)], top_k=1)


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


if __name__ == "__main__":
    unittest.main()
