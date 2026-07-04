from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

from openai import OpenAI, OpenAIError

from src.generation.openai.config import OpenAIGenerationConfig

logger = logging.getLogger(__name__)


class OpenAIResponsesClient:
    def __init__(self, config: OpenAIGenerationConfig, *, client: Any | None = None) -> None:
        if not config.api_key.strip():
            raise ValueError("Falta OPENAI_API_KEY para generar respuestas.")
        if config.max_output_tokens <= 0:
            raise ValueError("OPENAI_MAX_OUTPUT_TOKENS debe ser mayor que 0.")
        if config.timeout_seconds <= 0:
            raise ValueError("OPENAI_GENERATION_TIMEOUT_SECONDS debe ser mayor que 0.")
        if config.reasoning_effort not in {"none", "low", "medium", "high"}:
            raise ValueError("OPENAI_REASONING_EFFORT debe ser none, low, medium o high.")
        self.config = config
        self.client = client or OpenAI(api_key=config.api_key, timeout=config.timeout_seconds)

    def generate(self, instructions: str, user_input: str) -> str:
        try:
            response = self.client.responses.create(**self._request(instructions, user_input, stream=False))
        except OpenAIError as exc:
            raise RuntimeError(f"OpenAI no pudo generar la respuesta: {exc}") from exc
        _raise_for_incomplete_response(response)
        text = str(getattr(response, "output_text", "") or "").strip()
        if not text:
            raise RuntimeError("OpenAI devolvio una respuesta vacia.")
        logger.info("Respuesta generada con OpenAI model=%s", self.config.model)
        return text

    def generate_stream(self, instructions: str, user_input: str) -> Iterator[str]:
        yielded = False
        incomplete_reason = ""
        try:
            stream = self.client.responses.create(**self._request(instructions, user_input, stream=True))
            for event in stream:
                if getattr(event, "type", "") == "response.incomplete":
                    incomplete_reason = _incomplete_reason(getattr(event, "response", None))
                    continue
                if getattr(event, "type", "") != "response.output_text.delta":
                    continue
                delta = str(getattr(event, "delta", "") or "")
                if delta:
                    yielded = True
                    yield delta
        except OpenAIError as exc:
            raise RuntimeError(f"OpenAI no pudo generar la respuesta en streaming: {exc}") from exc
        if incomplete_reason:
            raise RuntimeError(
                "OpenAI dejo la respuesta incompleta"
                f" ({incomplete_reason}). Aumenta OPENAI_MAX_OUTPUT_TOKENS."
            )
        if not yielded:
            raise RuntimeError("OpenAI devolvio una respuesta vacia.")
        logger.info("Respuesta generada en streaming con OpenAI model=%s", self.config.model)

    def _request(self, instructions: str, user_input: str, *, stream: bool) -> dict[str, Any]:
        request: dict[str, Any] = {
            "model": self.config.model,
            "instructions": instructions,
            "input": user_input,
            "max_output_tokens": self.config.max_output_tokens,
            "stream": stream,
        }
        if self.config.reasoning_effort != "none":
            request["reasoning"] = {"effort": self.config.reasoning_effort}
        return request


def _raise_for_incomplete_response(response: Any) -> None:
    if getattr(response, "status", "") != "incomplete":
        return
    reason = _incomplete_reason(response)
    raise RuntimeError(
        "OpenAI dejo la respuesta incompleta"
        f" ({reason or 'motivo no indicado'}). Aumenta OPENAI_MAX_OUTPUT_TOKENS."
    )


def _incomplete_reason(response: Any) -> str:
    details = getattr(response, "incomplete_details", None)
    return str(getattr(details, "reason", "") or "")
