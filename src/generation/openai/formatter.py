from __future__ import annotations

import json
from dataclasses import asdict

from src.generation.openai.generator import RAGAnswer


def format_answer_markdown(answer: RAGAnswer) -> str:
    sources = format_answer_sources_markdown(answer)
    return f"{answer.answer.strip()}\n\n{sources}".strip()


def format_answer_sources_markdown(answer: RAGAnswer) -> str:
    if not answer.sources and not answer.omitted_chunks:
        return ""
    lines = ["Fuentes:"]
    for source in answer.sources:
        pages = ", ".join(str(page) for page in source.pages) if source.pages else "sin pagina"
        section = " > ".join(source.section_path) if source.section_path else "sin seccion"
        lines.append(f"- [{source.label}] {source.source_file} | paginas={pages} | seccion={section} | chunk={source.chunk_id}")
    if answer.omitted_chunks:
        lines.append(f"- Contexto omitido por presupuesto: {answer.omitted_chunks} chunk(s).")
    return "\n".join(lines).strip()


def format_answer_json(answer: RAGAnswer) -> str:
    return json.dumps(asdict(answer), ensure_ascii=False, indent=2)
