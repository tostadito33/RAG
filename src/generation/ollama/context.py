from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.generation.ollama.config import OllamaGenerationConfig


@dataclass(frozen=True)
class EvidenceSource:
    label: str
    chunk_id: str
    document_id: str
    source_file: str
    pages: list[int]
    section_path: list[str]
    rank: int
    score: float


@dataclass(frozen=True)
class EvidenceContext:
    text: str
    sources: list[EvidenceSource]
    omitted_chunks: int = 0


def build_evidence_context(results: list[dict[str, Any]], config: OllamaGenerationConfig) -> EvidenceContext:
    sources: list[EvidenceSource] = []
    blocks: list[str] = []
    used_chars = 0
    omitted = 0

    for index, result in enumerate(results, start=1):
        content = _clean_text(str(result.get("content") or ""))
        if not content:
            omitted += 1
            continue
        content = _trim(content, config.max_chunk_chars)
        metadata = result.get("metadata") or {}
        source = EvidenceSource(
            label=f"S{len(sources) + 1}",
            chunk_id=str(result.get("chunk_id") or ""),
            document_id=str(result.get("document_id") or ""),
            source_file=str(result.get("source_file") or ""),
            pages=[int(page) for page in metadata.get("pages") or [] if _is_int_like(page)],
            section_path=[str(part) for part in metadata.get("section_path") or [] if str(part).strip()],
            rank=int(result.get("rank") or index),
            score=float(result.get("score") or 0.0),
        )
        block = _format_source_block(source, content)
        if used_chars and used_chars + len(block) > config.max_context_chars:
            omitted += 1
            continue
        blocks.append(block)
        sources.append(source)
        used_chars += len(block)

    return EvidenceContext(text="\n\n".join(blocks), sources=sources, omitted_chunks=omitted)


def _format_source_block(source: EvidenceSource, content: str) -> str:
    section = " > ".join(source.section_path) if source.section_path else "Sin seccion"
    pages = ", ".join(str(page) for page in source.pages) if source.pages else "sin pagina"
    return (
        f"[{source.label}] chunk_id={source.chunk_id} | documento={source.source_file} | "
        f"paginas={pages} | seccion={section}\n"
        f"{content}"
    )


def _clean_text(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.strip().splitlines()).strip()


def _trim(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    trimmed = text[:max_chars].rsplit(" ", 1)[0].strip()
    return f"{trimmed}\n[Texto truncado por presupuesto de contexto]"


def _is_int_like(value: object) -> bool:
    try:
        int(value)
        return True
    except (TypeError, ValueError):
        return False

