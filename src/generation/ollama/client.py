from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass
from collections.abc import Iterator
from typing import Any

from src.generation.ollama.config import OllamaGenerationConfig

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


class OllamaClient:
    def __init__(self, config: OllamaGenerationConfig) -> None:
        self.config = config

    def chat(self, messages: list[ChatMessage]) -> str:
        payload = self._payload(messages, stream=False)
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.config.base_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise RuntimeError(
                "No se pudo conectar con Ollama. Comprueba que Ollama esta arrancado, "
                f"que el modelo '{self.config.model}' esta descargado y que OLLAMA_BASE_URL apunta a {self.config.base_url}."
            ) from exc
        except TimeoutError as exc:
            raise RuntimeError(f"Ollama no respondio antes de {self.config.timeout_seconds} segundos.") from exc

        parsed = _parse_json_response(body)
        message = parsed.get("message") or {}
        content = str(message.get("content") or "").strip()
        if not content:
            raise RuntimeError("Ollama devolvio una respuesta vacia.")
        logger.info("Respuesta generada con Ollama model=%s", self.config.model)
        return content

    def chat_stream(self, messages: list[ChatMessage]) -> Iterator[str]:
        payload = self._payload(messages, stream=True)
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.config.base_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        yielded_content = False
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                for raw_line in response:
                    line = raw_line.decode("utf-8").strip()
                    if not line:
                        continue
                    parsed = _parse_json_response(line)
                    message = parsed.get("message") or {}
                    content = str(message.get("content") or "")
                    if content:
                        yielded_content = True
                        yield content
                    if parsed.get("done") is True:
                        break
        except urllib.error.URLError as exc:
            raise RuntimeError(
                "No se pudo conectar con Ollama. Comprueba que Ollama esta arrancado, "
                f"que el modelo '{self.config.model}' esta descargado y que OLLAMA_BASE_URL apunta a {self.config.base_url}."
            ) from exc
        except TimeoutError as exc:
            raise RuntimeError(f"Ollama no respondio antes de {self.config.timeout_seconds} segundos.") from exc

        if not yielded_content:
            raise RuntimeError("Ollama devolvio una respuesta vacia.")
        logger.info("Respuesta generada en streaming con Ollama model=%s", self.config.model)

    def _payload(self, messages: list[ChatMessage], *, stream: bool) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "messages": [{"role": message.role, "content": message.content} for message in messages],
            "stream": stream,
            "options": {
                "temperature": self.config.temperature,
                "num_ctx": self.config.num_ctx,
                "num_predict": self.config.num_predict,
            },
        }


def _parse_json_response(body: str) -> dict[str, Any]:
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Ollama devolvio una respuesta no JSON.") from exc
    if not isinstance(parsed, dict):
        raise RuntimeError("Ollama devolvio un JSON inesperado.")
    if parsed.get("error"):
        raise RuntimeError(f"Ollama devolvio un error: {parsed['error']}")
    return parsed

