from __future__ import annotations

import unittest

from src.generation.ollama.client import ChatMessage
from src.generation.ollama.config import OllamaGenerationConfig
from src.generation.ollama.context import build_evidence_context
from src.generation.ollama.formatter import format_answer_markdown
from src.generation.ollama.generator import OllamaRAGGenerator


class OllamaGenerationTests(unittest.TestCase):
    def test_context_numbers_sources_and_preserves_traceability(self) -> None:
        config = OllamaGenerationConfig(max_context_chars=5000, max_chunk_chars=500)

        context = build_evidence_context([_result("c1"), _result("c2", pages=[2, 3])], config)

        self.assertEqual([source.label for source in context.sources], ["S1", "S2"])
        self.assertIn("[S1] chunk_id=c1", context.text)
        self.assertEqual(context.sources[1].pages, [2, 3])
        self.assertEqual(context.sources[0].section_path, ["Contrato", "Renovacion"])

    def test_generator_uses_ollama_client_with_grounded_prompt(self) -> None:
        client = _FakeClient("La renovacion es anual segun el contexto [S1].")
        generator = OllamaRAGGenerator(OllamaGenerationConfig(model="test-model"), client=client)

        answer = generator.answer("Como se renueva?", [_result("c1")])

        self.assertEqual(answer.model, "test-model")
        self.assertEqual(answer.sources[0].label, "S1")
        self.assertIn("[S1]", answer.answer)
        self.assertEqual(len(client.messages), 2)
        self.assertIn("Usa exclusivamente el CONTEXTO", client.messages[0].content)
        self.assertIn("CONTEXTO RECUPERADO", client.messages[1].content)
        self.assertIn("Como se renueva?", client.messages[1].content)

    def test_generator_streams_tokens_when_callback_is_provided(self) -> None:
        client = _FakeStreamingClient(["La renovacion", " es anual", " [S1]."])
        generator = OllamaRAGGenerator(OllamaGenerationConfig(model="test-model"), client=client)
        streamed: list[str] = []

        answer = generator.answer("Como se renueva?", [_result("c1")], on_token=streamed.append)

        self.assertEqual(streamed, ["La renovacion", " es anual", " [S1]."])
        self.assertEqual(answer.answer, "La renovacion es anual [S1].")
        self.assertEqual(len(client.messages), 2)

    def test_generator_does_not_call_model_without_context(self) -> None:
        client = _FakeClient("no deberia usarse")
        generator = OllamaRAGGenerator(OllamaGenerationConfig(), client=client)

        answer = generator.answer("Pregunta sin evidencias", [])

        self.assertEqual(answer.sources, [])
        self.assertEqual(client.messages, [])
        self.assertIn("contexto suficiente", answer.answer)

    def test_markdown_formatter_lists_sources(self) -> None:
        generator = OllamaRAGGenerator(OllamaGenerationConfig(), client=_FakeClient("Respuesta [S1]."))

        answer = generator.answer("Pregunta", [_result("c1")])
        formatted = format_answer_markdown(answer)

        self.assertIn("Respuesta [S1].", formatted)
        self.assertIn("[S1] doc.pdf", formatted)
        self.assertIn("chunk=c1", formatted)


def _result(chunk_id: str, pages: list[int] | None = None) -> dict:
    return {
        "chunk_id": chunk_id,
        "document_id": "doc",
        "source_file": "doc.pdf",
        "content": "La renovacion del contrato de mantenimiento sera anual y se comunicara por escrito.",
        "score": 0.5,
        "rank": 1,
        "metadata": {
            "pages": pages or [1],
            "section_path": ["Contrato", "Renovacion"],
            "security_level": "D",
            "security_level_id": 3,
        },
    }


class _FakeClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.messages: list[ChatMessage] = []

    def chat(self, messages: list[ChatMessage]) -> str:
        self.messages = messages
        return self.response

class _FakeStreamingClient(_FakeClient):
    def __init__(self, tokens: list[str]) -> None:
        super().__init__("".join(tokens))
        self.tokens = tokens

    def chat_stream(self, messages: list[ChatMessage]):
        self.messages = messages
        yield from self.tokens



if __name__ == "__main__":
    unittest.main()
