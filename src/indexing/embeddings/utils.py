from __future__ import annotations

import json
from typing import Any


def to_chroma_metadata(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    output: dict[str, str | int | float | bool] = {}
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            output[key] = value
        else:
            output[key] = json.dumps(value, ensure_ascii=False)
    return output


def parse_json_field(value: Any, fallback: Any) -> Any:
    if value is None:
        return fallback
    if isinstance(value, (list, dict)):
        return value
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return fallback
    return fallback


def quality_flags(content: str, embedding_text: str, used_fallback: bool, min_chars: int) -> list[str]:
    flags = []
    lowered = f"{content}\n{embedding_text}".lower()
    if "[ilegible]" in lowered:
        flags.append("has_ilegible")
    if "__________" in content or "__________" in embedding_text:
        flags.append("has_placeholders")
    if len(embedding_text.strip()) < min_chars * 2:
        flags.append("very_short_chunk")
    if not embedding_text.strip():
        flags.append("empty_embedding_text")
    if used_fallback:
        flags.append("missing_content_for_embedding")
    return flags
