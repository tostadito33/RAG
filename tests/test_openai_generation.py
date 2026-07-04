from __future__ import annotations

import unittest

from src.generation.openai.client import OpenAIResponsesClient
from src.generation.openai.config import OpenAIGenerationConfig
from src.generation.openai.context import build_evidence_context
from src.generation.openai.formatter import format_answer_markdown
from src.generation.openai.generator import OpenAIRAGGenerator


class OpenAIGenerationTests(unittest.TestCase):
    def test_context_numbers_sources_and_preserves_traceability(self) -> None:
        config = OpenAIGenerationConfig(max_context_chars=5000, max_chunk_chars=500)
        context = build_evidence_context([_result("c1"), _result("c2", pages=[2, 3])], config)
        self.assertEqual([source.label for source in context.sources], ["S1", "S2"])
        self.assertIn("[S1] chunk_id=c1", context.text)
        self.assertEqual(context.sources[1].pages, [2, 3])
        self.assertEqual(context.sources[0].section_path, ["Contrato", "Renovacion"])

    def test_generator_uses_openai_client_with_grounded_prompt(self) -> None:
        client = _FakeClient("La renovacion es anual segun el contexto [S1].")
        generator = OpenAIRAGGenerator(OpenAIGenerationConfig(model="test-model"), client=client)
        answer = generator.answer("Como se renueva?", [_result("c1")])
        self.assertEqual(answer.model, "test-model")
        self.assertEqual(answer.sources[0].label, "S1")
        self.assertIn("[S1]", answer.answer)
        self.assertIn("Usa exclusivamente el CONTEXTO", client.instructions)
        self.assertIn("CONTEXTO RECUPERADO", client.user_input)
        self.assertIn("Como se renueva?", client.user_input)

    def test_generator_streams_tokens_when_callback_is_provided(self) -> None:
        client = _FakeStreamingClient(["La renovacion", " es anual", " [S1]."])
        generator = OpenAIRAGGenerator(OpenAIGenerationConfig(model="test-model"), client=client)
        streamed: list[str] = []
        answer = generator.answer("Como se renueva?", [_result("c1")], on_token=streamed.append)
        self.assertEqual(streamed, ["La renovacion", " es anual", " [S1]."])
        self.assertEqual(answer.answer, "La renovacion es anual [S1].")

    def test_generator_does_not_call_model_without_context(self) -> None:
        client = _FakeClient("no deberia usarse")
        generator = OpenAIRAGGenerator(OpenAIGenerationConfig(), client=client)
        answer = generator.answer("Pregunta sin evidencias", [])
        self.assertEqual(answer.sources, [])
        self.assertEqual(client.calls, 0)
        self.assertIn("contexto suficiente", answer.answer)

    def test_openai_client_builds_responses_request(self) -> None:
        sdk = _FakeSDK("Respuesta [S1].")
        client = OpenAIResponsesClient(
            OpenAIGenerationConfig(
                api_key="sk-test",
                model="gpt-5-mini",
                reasoning_effort="low",
                max_output_tokens=700,
            ),
            client=sdk,
        )
        result = client.generate("Instrucciones", "Pregunta y contexto")
        self.assertEqual(result, "Respuesta [S1].")
        self.assertEqual(sdk.responses.kwargs["model"], "gpt-5-mini")
        self.assertEqual(sdk.responses.kwargs["reasoning"], {"effort": "low"})
        self.assertEqual(sdk.responses.kwargs["max_output_tokens"], 700)
        self.assertEqual(sdk.responses.kwargs["instructions"], "Instrucciones")

    def test_openai_client_streams_response_deltas(self) -> None:
        sdk = _FakeStreamingSDK(["Respuesta", " [S1]."])
        client = OpenAIResponsesClient(OpenAIGenerationConfig(api_key="sk-test"), client=sdk)
        self.assertEqual(list(client.generate_stream("Instrucciones", "Entrada")), ["Respuesta", " [S1]."])
        self.assertTrue(sdk.responses.kwargs["stream"])

    def test_openai_client_rejects_incomplete_response(self) -> None:
        sdk = _FakeSDK("Respuesta cortada")
        sdk.responses.response_status = "incomplete"
        with self.assertRaisesRegex(RuntimeError, "OPENAI_MAX_OUTPUT_TOKENS"):
            OpenAIResponsesClient(OpenAIGenerationConfig(api_key="sk-test"), client=sdk).generate(
                "Instrucciones", "Entrada"
            )

    def test_markdown_formatter_lists_sources(self) -> None:
        generator = OpenAIRAGGenerator(OpenAIGenerationConfig(), client=_FakeClient("Respuesta [S1]."))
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
        "metadata": {"pages": pages or [1], "section_path": ["Contrato", "Renovacion"]},
    }


class _FakeClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.instructions = ""
        self.user_input = ""
        self.calls = 0

    def generate(self, instructions: str, user_input: str) -> str:
        self.calls += 1
        self.instructions = instructions
        self.user_input = user_input
        return self.response


class _FakeStreamingClient(_FakeClient):
    def __init__(self, tokens: list[str]) -> None:
        super().__init__("".join(tokens))
        self.tokens = tokens

    def generate_stream(self, instructions: str, user_input: str):
        self.calls += 1
        self.instructions = instructions
        self.user_input = user_input
        yield from self.tokens


class _FakeResponse:
    def __init__(self, output_text: str, status: str = "completed") -> None:
        self.output_text = output_text
        self.status = status
        self.incomplete_details = type("IncompleteDetails", (), {"reason": "max_output_tokens"})()


class _FakeResponses:
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.kwargs = {}
        self.response_status = "completed"

    def create(self, **kwargs):
        self.kwargs = kwargs
        return _FakeResponse(self.output_text, self.response_status)


class _FakeSDK:
    def __init__(self, output_text: str) -> None:
        self.responses = _FakeResponses(output_text)


class _FakeEvent:
    type = "response.output_text.delta"

    def __init__(self, delta: str) -> None:
        self.delta = delta


class _FakeStreamingResponses:
    def __init__(self, deltas: list[str]) -> None:
        self.events = [_FakeEvent(delta) for delta in deltas]
        self.kwargs = {}

    def create(self, **kwargs):
        self.kwargs = kwargs
        return iter(self.events)


class _FakeStreamingSDK:
    def __init__(self, deltas: list[str]) -> None:
        self.responses = _FakeStreamingResponses(deltas)


if __name__ == "__main__":
    unittest.main()
