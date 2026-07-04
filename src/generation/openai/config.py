from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


@dataclass(frozen=True)
class OpenAIGenerationConfig:
    api_key: str = ""
    model: str = "gpt-5-mini"
    reasoning_effort: str = "low"
    max_output_tokens: int = 900
    timeout_seconds: int = 180
    max_context_chars: int = 18000
    max_chunk_chars: int = 2600
    min_sources: int = 1


def load_openai_generation_config(
    *,
    model: str | None = None,
    reasoning_effort: str | None = None,
    max_output_tokens: int | None = None,
    timeout_seconds: int | None = None,
    max_context_chars: int | None = None,
    max_chunk_chars: int | None = None,
) -> OpenAIGenerationConfig:
    load_dotenv(Path.cwd() / ".env")
    return OpenAIGenerationConfig(
        api_key=os.getenv("OPENAI_API_KEY", ""),
        model=model or os.getenv("OPENAI_GENERATION_MODEL", "gpt-5-mini"),
        reasoning_effort=reasoning_effort or os.getenv("OPENAI_REASONING_EFFORT", "low"),
        max_output_tokens=(
            max_output_tokens
            if max_output_tokens is not None
            else _int_env("OPENAI_MAX_OUTPUT_TOKENS", 900)
        ),
        timeout_seconds=(
            timeout_seconds
            if timeout_seconds is not None
            else _int_env("OPENAI_GENERATION_TIMEOUT_SECONDS", 180)
        ),
        max_context_chars=(
            max_context_chars
            if max_context_chars is not None
            else _int_env("RAG_MAX_CONTEXT_CHARS", 18000)
        ),
        max_chunk_chars=(
            max_chunk_chars
            if max_chunk_chars is not None
            else _int_env("RAG_MAX_CHUNK_CHARS", 2600)
        ),
    )
