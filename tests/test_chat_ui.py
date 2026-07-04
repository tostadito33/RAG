from __future__ import annotations

import unittest
from dataclasses import dataclass

from src.generation.openai.context import EvidenceSource
from src.generation.openai.generator import RAGAnswer
from src.retrieval.hybrid.chat_ui import (
    ChatUIApp,
    INDEX_HTML,
    _asset_response,
    _retrieved_result,
    server_url,
)


class ChatUITests(unittest.TestCase):
    def test_app_answers_with_retrieval_and_generation_payload(self) -> None:
        retriever = _FakeRetriever()
        generator = _FakeGenerator()
        app = ChatUIApp(retriever, generator, filters={"source_file": "doc.pdf"}, max_security_level=3)

        payload = app.answer(" Como se renueva? ")

        self.assertEqual(retriever.calls[0]["query"], "Como se renueva?")
        self.assertEqual(retriever.calls[0]["filters"], {"source_file": "doc.pdf"})
        self.assertEqual(retriever.calls[0]["max_security_level"], 3)
        self.assertEqual(generator.calls[0]["question"], "Como se renueva?")
        self.assertEqual(payload["answer"], "La renovacion es anual [S1].")
        self.assertEqual(payload["sources"][0]["label"], "S1")
        self.assertEqual(payload["retrieved"][0]["chunk_id"], "c1")
        self.assertEqual(payload["retrieved"][0]["fusion"]["bm25_rank"], 2)
        self.assertEqual(payload["diagnostics"]["hybrid_count"], 1)

    def test_empty_question_is_rejected(self) -> None:
        app = ChatUIApp(_FakeRetriever(), _FakeGenerator())

        with self.assertRaisesRegex(ValueError, "pregunta"):
            app.answer("   ")

    def test_retrieved_result_keeps_traceability_for_ui(self) -> None:
        result = _result()

        formatted = _retrieved_result(result)

        self.assertEqual(formatted["source_file"], "doc.pdf")
        self.assertEqual(formatted["pages"], [1])
        self.assertEqual(formatted["section_path"], ["Contrato", "Renovacion"])
        self.assertIn("renovacion", formatted["content"])

    def test_index_html_loads_assets_and_theme_toggle(self) -> None:
        self.assertIn("/assets/app.js", INDEX_HTML)
        self.assertIn("theme-toggle", INDEX_HTML)
        self.assertIn("Fuentes recuperadas", INDEX_HTML)

        app_js = _asset_response("/assets/app.js")
        self.assertIsNotNone(app_js)
        self.assertIn("/api/answer", app_js[0])
        self.assertIn("rag-chat-theme", app_js[0])

        css = _asset_response("/assets/styles.css")
        self.assertIsNotNone(css)
        self.assertIn('html[data-theme="dark"]', css[0])

    def test_server_url_normalizes_bind_all_host(self) -> None:
        fake_server = type("Server", (), {"server_address": ("0.0.0.0", 7860)})()

        self.assertEqual(server_url(fake_server), "http://127.0.0.1:7860")


class _FakeRetriever:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.last_diagnostics = _Diagnostics()

    def search(self, query: str, filters=None, max_security_level=None):
        self.calls.append(
            {
                "query": query,
                "filters": filters,
                "max_security_level": max_security_level,
            }
        )
        return [_result()]


class _FakeGenerator:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def answer(self, question: str, results: list[dict]) -> RAGAnswer:
        self.calls.append({"question": question, "results": results})
        return RAGAnswer(
            question=question,
            answer="La renovacion es anual [S1].",
            sources=[
                EvidenceSource(
                    label="S1",
                    chunk_id="c1",
                    document_id="doc",
                    source_file="doc.pdf",
                    pages=[1],
                    section_path=["Contrato", "Renovacion"],
                    rank=1,
                    score=0.9,
                )
            ],
            model="test-model",
            omitted_chunks=0,
        )


@dataclass
class _Diagnostics:
    bm25_count: int = 1
    embedding_count: int = 1
    hybrid_count: int = 1
    reranked_count: int = 1
    warnings: list[str] = None
    timings: dict[str, float] = None

    def __post_init__(self) -> None:
        self.warnings = self.warnings or []
        self.timings = self.timings or {"total_ms": 1.2}


def _result() -> dict:
    return {
        "chunk_id": "c1",
        "document_id": "doc",
        "source_file": "doc.pdf",
        "content": "La renovacion del contrato sera anual.",
        "score": 0.9,
        "rank": 1,
        "retriever": "hybrid_rrf_reranked",
        "metadata": {
            "pages": [1],
            "section_path": ["Contrato", "Renovacion"],
            "security_level": "D",
            "security_level_id": 3,
        },
        "fusion": {
            "bm25_rank": 2,
            "embedding_rank": 1,
            "rrf_score": 0.03,
        },
        "reranker_score": 0.9,
    }


if __name__ == "__main__":
    unittest.main()
