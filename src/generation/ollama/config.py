from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw else default


@dataclass(frozen=True)
class OllamaGenerationConfig:
    model: str = "llama3.1:8b"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.2
    num_ctx: int = 8192
    num_predict: int = 900
    timeout_seconds: int = 180
    max_context_chars: int = 18000
    max_chunk_chars: int = 2600
    min_sources: int = 1


def load_ollama_generation_config(
    *,
    model: str | None = None,
    base_url: str | None = None,
    temperature: float | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
    timeout_seconds: int | None = None,
    max_context_chars: int | None = None,
    max_chunk_chars: int | None = None,
) -> OllamaGenerationConfig:
    load_dotenv(Path.cwd() / ".env")
    return OllamaGenerationConfig(
        model=model or os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
        base_url=(base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/"),
        temperature=temperature if temperature is not None else _float_env("OLLAMA_TEMPERATURE", 0.2),
        num_ctx=num_ctx if num_ctx is not None else _int_env("OLLAMA_NUM_CTX", 8192),
        num_predict=num_predict if num_predict is not None else _int_env("OLLAMA_NUM_PREDICT", 900),
        timeout_seconds=timeout_seconds if timeout_seconds is not None else _int_env("OLLAMA_TIMEOUT_SECONDS", 360),
        max_context_chars=max_context_chars if max_context_chars is not None else _int_env("RAG_MAX_CONTEXT_CHARS", 18000),
        max_chunk_chars=max_chunk_chars if max_chunk_chars is not None else _int_env("RAG_MAX_CHUNK_CHARS", 2600),
    )

