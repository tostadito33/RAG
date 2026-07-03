from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

from src.extraccion_limpieza.security import SECURITY_ALIASES, SECURITY_DETAILS

CHUNKING_VERSION = "1.0"
CHUNKING_STRATEGY = "semantic_hierarchical_hybrid"
CHUNK_TARGET_TOKENS = 500
CHUNK_MIN_TOKENS = 120
CHUNK_MAX_TOKENS = 900
CHUNK_OVERLAP_TOKENS = 80

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*", re.S)
PAGE_RE = re.compile(r"^\s*<!--\s*page:\s*(\d+)\s*-->\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_LINE_RE = re.compile(r"^\s*\|.*\|\s*$")
LEGAL_SECTION_RE = re.compile(
    r"(?i)^(?:\d+(?:\s*[.-]){1,2}|ANEXO(?:\s+[A-Z0-9IVXLCDM]+)?|CL(?:[ÁA]|Ã)USULA\s+\S|"
    r"PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|S[ÉE]PTIMA|OCTAVA|NOVENA|D[ÉE]CIMA)\b"
)
LEGAL_SUBSECTION_RE = re.compile(r"(?i)^(?:\d+(?:\.\d+)+(?:\s*[.-]){0,2}|[a-z]\.)\s+\S")
FAQ_RE = re.compile(r"^[¿?].+\?\s*$")
CRITICAL_TOKEN_RE = re.compile(
    r"(?ix)"
    r"\b[\w.+-]+@[\w.-]+\.\w+\b|"
    r"https?://[^\s)>\"]+|www\.[^\s)>\"]+|"
    r"\b\d+(?:[.,]\d+)?\s?%|"
    r"\b\d+(?:[.,]\d+)?\s?(?:EUR|€|euros?)|"
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|"
    r"\b[A-Z]{2,}(?:_[A-Z0-9]+){2,}\b|"
    r"\b[A-ZÁÉÍÓÚÑ]{2,}(?:\s+[A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑ-]+){0,3}\b|"
    r"\b(?:[ABCDEFGHJKLMNPQRSUVW]\d{7}[0-9A-J]|[XYZ]\d{7}[A-Z]|\d{8}[A-Z])\b|"
    r"\b(?:\+?\d[\d\s().-]{7,}\d)\b"
)
_TIKTOKEN_ENCODING = None
_TIKTOKEN_CHECKED = False


@dataclass
class ParsedBlock:
    text: str
    section_path: list[str]
    pages: set[int] = field(default_factory=set)
    block_type: str = "general_text"


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    source_file: str
    file_hash_sha256: str
    pages: list[int]
    section_path: list[str]
    content: str
    content_for_embedding: str
    content_for_bm25: str
    security_level: str
    security_level_id: int
    token_count: int
    char_count: int
    should_index: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "source_file": self.source_file,
            "file_hash_sha256": self.file_hash_sha256,
            "pages": self.pages,
            "section_path": self.section_path,
            "content": self.content,
            "content_for_embedding": self.content_for_embedding,
            "content_for_bm25": self.content_for_bm25,
            "security_level": self.security_level,
            "security_level_id": self.security_level_id,
            "token_count": self.token_count,
            "char_count": self.char_count,
            "should_index": self.should_index,
        }


@dataclass
class ChunkingResult:
    output_dir: Path
    chunks_file: Path
    num_chunks: int
    warnings: list[str] = field(default_factory=list)
    skipped: bool = False


def chunk_document_folder(output_dir: Path, force: bool = False) -> ChunkingResult:
    output_dir = output_dir.resolve()
    clean_path = output_dir / "document_limpio.md"
    metadata_path = output_dir / "document_metadata.json"
    chunks_path = output_dir / "chunks.json"
    if not clean_path.exists():
        raise FileNotFoundError(
            f"No se encontro document_limpio.md en {output_dir}. "
            "Ejecuta primero `python -m src.cli process-file \"PDFs/tu_documento.pdf\"` "
            "o revisa que la carpeta de outputs sea la correcta."
        )
    if not metadata_path.exists():
        raise FileNotFoundError(metadata_path)
    if chunks_path.exists() and not force:
        return ChunkingResult(output_dir=output_dir, chunks_file=chunks_path, num_chunks=0, skipped=True)

    clean_markdown = clean_path.read_text(encoding="utf-8-sig")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    frontmatter, blocks = _parse_markdown(clean_markdown)
    flat_metadata = _flat_metadata(metadata, frontmatter)
    security_level, security_level_id = _security_values(metadata, flat_metadata)
    chunks, warnings = _build_chunks(blocks, flat_metadata, security_level, security_level_id)
    warnings.extend(_validate_chunks(chunks, clean_markdown))
    _write_chunks_json(chunks_path, {**flat_metadata, "security_level": security_level}, chunks)
    _update_metadata(metadata_path, metadata, chunks, warnings)
    return ChunkingResult(output_dir=output_dir, chunks_file=chunks_path, num_chunks=len(chunks), warnings=warnings)


def chunk_all_documents(outputs_dir: Path, force: bool = False) -> list[ChunkingResult]:
    outputs_dir = outputs_dir.resolve()
    results: list[ChunkingResult] = []
    if not outputs_dir.exists():
        return results
    for folder in sorted(path for path in outputs_dir.iterdir() if path.is_dir()):
        if (folder / "document_limpio.md").exists() and (folder / "document_metadata.json").exists():
            results.append(chunk_document_folder(folder, force=force))
    return results


def _parse_markdown(markdown: str) -> tuple[dict[str, Any], list[ParsedBlock]]:
    frontmatter, body = _parse_frontmatter(markdown)
    blocks: list[ParsedBlock] = []
    section_stack: list[tuple[int, str]] = []
    document_title = str(frontmatter.get("title") or "")
    current_page: int | None = None
    buffer: list[str] = []
    buffer_pages: set[int] = set()
    buffer_type = "general_text"

    def flush() -> None:
        nonlocal buffer, buffer_pages, buffer_type
        text = "\n".join(buffer).strip()
        if text and not _is_title_only(text):
            path = [title for _, title in section_stack]
            if document_title and (not path or path[0] != document_title):
                path = [document_title, *path]
            blocks.append(ParsedBlock(text=text, section_path=path or ["Documento"], pages=set(buffer_pages), block_type=buffer_type))
        buffer = []
        buffer_pages = set()
        buffer_type = "general_text"

    lines = body.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        page_match = PAGE_RE.match(line)
        if page_match:
            current_page = int(page_match.group(1))
            index += 1
            continue
        heading = HEADING_RE.match(line.strip())
        if heading:
            title = heading.group(2).strip()
            level = _semantic_heading_level(len(heading.group(1)), title)
            flush()
            while section_stack and section_stack[-1][0] >= level:
                section_stack.pop()
            section_stack.append((level, title))
            index += 1
            continue
        if TABLE_LINE_RE.match(line.strip()):
            flush()
            table_lines = []
            while index < len(lines) and (TABLE_LINE_RE.match(lines[index].strip()) or not lines[index].strip()):
                if lines[index].strip():
                    table_lines.append(lines[index].rstrip())
                index += 1
            if table_lines:
                path = [title for _, title in section_stack] or ["Documento"]
                blocks.append(
                    ParsedBlock(
                        text="\n".join(table_lines),
                        section_path=path,
                        pages={current_page} if current_page else set(),
                        block_type="table",
                    )
                )
            continue
        if not line.strip():
            buffer.append("")
            index += 1
            continue
        inferred_type = _infer_block_type(line.strip(), section_stack)
        if inferred_type in {"faq", "legal_clause", "legal_subclause"} and buffer:
            flush()
        buffer.append(line)
        if current_page:
            buffer_pages.add(current_page)
        buffer_type = _stronger_type(buffer_type, inferred_type)
        index += 1
    flush()
    return frontmatter, blocks


def _parse_frontmatter(markdown: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_RE.match(markdown)
    if not match:
        return {}, markdown
    metadata: dict[str, Any] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"')
    return metadata, markdown[match.end() :]


def _build_chunks(
    blocks: list[ParsedBlock],
    metadata: dict,
    security_level: str,
    security_level_id: int,
) -> tuple[list[Chunk], list[str]]:
    warnings: list[str] = []
    chunks: list[Chunk] = []
    blocks = _merge_small_blocks(blocks)
    pending: ParsedBlock | None = None
    for block in blocks:
        if _count_tokens(block.text) < CHUNK_MIN_TOKENS and pending and _can_merge(pending, block):
            pending = ParsedBlock(
                text=f"{pending.text.rstrip()}\n\n{block.text.strip()}",
                section_path=block.section_path or pending.section_path,
                pages=pending.pages | block.pages,
                block_type=pending.block_type if pending.block_type != "general_text" else block.block_type,
            )
            continue
        if pending:
            chunks.extend(_block_to_chunks(pending, metadata, security_level, security_level_id, len(chunks), warnings))
        pending = block
    if pending:
        chunks.extend(_block_to_chunks(pending, metadata, security_level, security_level_id, len(chunks), warnings))
    return [chunk for chunk in chunks if chunk.should_index], warnings


def _block_to_chunks(
    block: ParsedBlock,
    metadata: dict,
    security_level: str,
    security_level_id: int,
    offset: int,
    warnings: list[str],
) -> list[Chunk]:
    text_parts = _split_block(block)
    chunks = []
    total = len(text_parts)
    for part_index, text in enumerate(text_parts, start=1):
        content = text.strip()
        if not content or _title_only(content):
            continue
        block_type = _effective_block_type(block, content)
        if block_type == "faq" and block.section_path:
            question = block.section_path[-1]
            if question not in content:
                content = f"{question}\n\n{content}"
        if total > 1:
            content = f"{content}\n\nParte {part_index} de {total}."
        token_count = _count_tokens(content)
        if token_count > CHUNK_MAX_TOKENS:
            warnings.append(f"Chunk grande generado en {' > '.join(block.section_path)}: {token_count} tokens.")
        chunk_number = offset + len(chunks) + 1
        chunks.append(
            Chunk(
                chunk_id=f"{metadata.get('document_id', 'doc')}_c{chunk_number:04d}",
                document_id=str(metadata.get("document_id") or ""),
                source_file=str(metadata.get("source_file") or ""),
                file_hash_sha256=str(metadata.get("file_hash_sha256") or ""),
                pages=sorted(block.pages),
                section_path=block.section_path or ["Documento"],
                content=content,
                content_for_embedding=_embedding_text(metadata, block.section_path, content, total, part_index),
                content_for_bm25=_bm25_text(metadata, block.section_path, content),
                security_level=security_level,
                security_level_id=security_level_id,
                token_count=token_count,
                char_count=len(content),
                should_index=True,
            )
        )
    return chunks


def _merge_small_blocks(blocks: list[ParsedBlock]) -> list[ParsedBlock]:
    if not blocks:
        return []
    merged: list[ParsedBlock] = []
    pending = blocks[0]
    for block in blocks[1:]:
        if _should_merge_blocks(pending, block):
            pending = ParsedBlock(
                text=f"{pending.text.rstrip()}\n\n{block.text.strip()}",
                section_path=pending.section_path,
                pages=pending.pages | block.pages,
                block_type=pending.block_type if pending.block_type != "general_text" else block.block_type,
            )
            continue
        merged.append(pending)
        pending = block
    merged.append(pending)
    return merged


def _should_merge_blocks(first: ParsedBlock, second: ParsedBlock) -> bool:
    if first.section_path != second.section_path:
        return False
    if first.block_type in {"faq", "table", "legal_clause", "legal_subclause"}:
        return False
    if second.block_type in {"faq", "table", "legal_clause", "legal_subclause"}:
        return False
    first_tokens = _count_tokens(first.text)
    second_tokens = _count_tokens(second.text)
    if first_tokens >= CHUNK_MIN_TOKENS and second_tokens >= CHUNK_MIN_TOKENS:
        return False
    combined = f"{first.text.rstrip()}\n\n{second.text.strip()}"
    return _count_tokens(combined) <= CHUNK_MAX_TOKENS


def _split_block(block: ParsedBlock) -> list[str]:
    token_count = _count_tokens(block.text)
    if token_count <= CHUNK_MAX_TOKENS:
        return [block.text]
    if block.block_type == "table":
        return _split_table(block.text)
    if block.block_type == "bullet_list":
        return _split_list(block.text)
    return _split_text_by_tokens(block.text, CHUNK_MAX_TOKENS, CHUNK_OVERLAP_TOKENS)


def _split_table(text: str) -> list[str]:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) <= 4:
        return [text]
    separator = r"\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*"
    header = lines[:2] if len(lines) > 1 and re.fullmatch(separator, lines[1]) else lines[:1]
    rows = lines[len(header) :]
    parts = []
    current = header.copy()
    for row in rows:
        candidate = "\n".join([*current, row])
        if len(current) > len(header) and _count_tokens(candidate) > CHUNK_TARGET_TOKENS:
            parts.append("\n".join(current))
            current = [*header, row]
        else:
            current.append(row)
    if len(current) > len(header):
        parts.append("\n".join(current))
    return parts or [text]


def _split_list(text: str) -> list[str]:
    lines = text.splitlines()
    groups: list[str] = []
    current: list[str] = []
    for line in lines:
        candidate = "\n".join([*current, line])
        if current and _count_tokens(candidate) > CHUNK_MAX_TOKENS:
            groups.append("\n".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        groups.append("\n".join(current))
    return groups


def _split_text_by_tokens(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        return []
    parts: list[str] = []
    current: list[str] = []
    for paragraph in paragraphs:
        candidate = "\n\n".join([*current, paragraph]).strip()
        if current and _count_tokens(candidate) > max_tokens:
            parts.extend(_split_large_paragraph("\n\n".join(current), max_tokens, overlap_tokens))
            current = [paragraph]
        else:
            current.append(paragraph)
    if current:
        parts.extend(_split_large_paragraph("\n\n".join(current), max_tokens, overlap_tokens))
    return parts


def _split_large_paragraph(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    if _count_tokens(text) <= max_tokens:
        return [text.strip()]
    words = text.split()
    approx_per_token = max(1, int(len(words) / max(1, _count_tokens(text))))
    window = max(80, max_tokens * approx_per_token)
    overlap = max(0, overlap_tokens * approx_per_token)
    parts = []
    start = 0
    while start < len(words):
        end = min(len(words), start + window)
        parts.append(" ".join(words[start:end]).strip())
        if end == len(words):
            break
        start = max(end - overlap, start + 1)
    return parts


def _flat_metadata(metadata: dict, frontmatter: dict) -> dict:
    security = metadata.get("security") or {}
    return {
        "document_id": metadata.get("document_id") or frontmatter.get("document_id"),
        "source_file": metadata.get("source_file") or frontmatter.get("source_file"),
        "file_hash_sha256": metadata.get("file_hash_sha256") or frontmatter.get("file_hash_sha256"),
        "security_level": security.get("level") or frontmatter.get("security_level") or "D",
    }


def _security_values(metadata: dict, flat_metadata: dict) -> tuple[str, int]:
    raw = str(flat_metadata.get("security_level") or "D").strip()
    level = SECURITY_ALIASES.get(raw.lower(), raw.upper())
    if level in SECURITY_DETAILS:
        return level, SECURITY_DETAILS[level]["level_id"]
    security = metadata.get("security") or {}
    return str(security.get("level") or "D"), int(security.get("level_id") or 3)


def _validate_chunks(chunks: list[Chunk], source_markdown: str) -> list[str]:
    warnings: list[str] = []
    required = [
        "chunk_id",
        "document_id",
        "source_file",
        "section_path",
        "content",
        "content_for_embedding",
        "content_for_bm25",
        "security_level",
    ]
    for index, chunk in enumerate(chunks, start=1):
        data = chunk.to_dict()
        for field in required:
            if not data.get(field):
                warnings.append(f"Chunk {index} no tiene campo obligatorio: {field}.")
        if chunk.token_count > CHUNK_MAX_TOKENS:
            warnings.append(f"Chunk {chunk.chunk_id} supera {CHUNK_MAX_TOKENS} tokens ({chunk.token_count}).")
    source_tokens = _extract_critical_tokens(source_markdown)
    chunk_tokens = _extract_critical_tokens("\n\n".join(chunk.content for chunk in chunks))
    missing = sorted(source_tokens - chunk_tokens)
    if missing:
        warnings.append("Tokens criticos no presentes en chunks: " + ", ".join(missing[:20]))
    return warnings


def _update_metadata(metadata_path: Path, metadata: dict, chunks: list[Chunk], warnings: list[str]) -> None:
    token_counts = [chunk.token_count for chunk in chunks]
    metadata["chunking"] = {
        "status": "processed",
        "chunking_version": CHUNKING_VERSION,
        "strategy": CHUNKING_STRATEGY,
        "processed_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "chunks_file": "chunks.json",
        "num_chunks": len(chunks),
        "avg_tokens": round(mean(token_counts), 2) if token_counts else 0,
        "max_tokens": max(token_counts) if token_counts else 0,
        "min_tokens": min(token_counts) if token_counts else 0,
        "warnings": warnings,
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_chunks_json(path: Path, metadata: dict, chunks: list[Chunk]) -> None:
    payload = {
        "document_id": metadata.get("document_id"),
        "source_file": metadata.get("source_file"),
        "file_hash_sha256": metadata.get("file_hash_sha256"),
        "security_level": metadata.get("security_level"),
        "chunking_version": CHUNKING_VERSION,
        "chunking_strategy": CHUNKING_STRATEGY,
        "chunks": [chunk.to_dict() for chunk in chunks],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _semantic_heading_level(markdown_level: int, title: str) -> int:
    if LEGAL_SUBSECTION_RE.match(title):
        return 3
    if LEGAL_SECTION_RE.match(title):
        return 2
    if FAQ_RE.match(title):
        return 2
    return markdown_level


def _infer_block_type(text: str, section_stack: list[tuple[int, str]] | None = None) -> str:
    first_line = text.splitlines()[0].strip()
    section_titles = " ".join(title for _, title in (section_stack or []))
    combined = f"{section_titles} {first_line}"
    if FAQ_RE.match(first_line):
        return "faq"
    if LEGAL_SUBSECTION_RE.match(first_line):
        return "legal_subclause"
    if LEGAL_SECTION_RE.match(first_line):
        return "legal_clause"
    if re.search(r"(?i)\b(seguridad|medidas?\s+de\s+seguridad|rgpd|protecci[oó]n\s+de\s+datos)\b", combined):
        return "security_measure"
    if re.search(r"(?i)^\s*[-*+]\s+", first_line):
        return "bullet_list"
    if re.search(r"(?i)\b(definici[oó]n|competencia)\b", combined):
        return "definition"
    if re.search(r"(?i)\b(email|tel[eé]fono|contacto|url|web|c[oó]digo)\b", combined):
        return "metadata_reference"
    return "general_text"


def _effective_block_type(block: ParsedBlock, content: str) -> str:
    path_text = " ".join(block.section_path)
    if block.block_type == "table":
        if re.search(r"(?i)\bresponsabilidad|tareas|conocimientos\s+espec", content):
            return "responsibility_task"
        return "table"
    if block.block_type != "general_text":
        return block.block_type
    if re.search(r"(?i)(?:^|\s)\d+(?:\.\d+)+(?:\s*[.-]){0,2}\s", path_text):
        return "legal_subclause"
    if re.search(r"(?i)\bCL(?:[ÁA]|Ã)USULA\s+\S|(?:^|\s)\d+(?:\s*[.-]){1,2}\s", path_text):
        return "legal_clause"
    if re.search(r"[¿?][^?]+\?", path_text):
        return "faq"
    inferred = _infer_block_type(content)
    if inferred != "general_text":
        return inferred
    if len(block.section_path) >= 3:
        return "subsection"
    if len(block.section_path) >= 2:
        return "section"
    return "general_text"


def _stronger_type(current: str, inferred: str) -> str:
    priority = {
        "general_text": 0,
        "section": 1,
        "subsection": 2,
        "metadata_reference": 3,
        "bullet_list": 4,
        "definition": 5,
        "security_measure": 6,
        "legal_clause": 7,
        "legal_subclause": 8,
        "faq": 9,
        "table": 10,
    }
    return inferred if priority.get(inferred, 0) > priority.get(current, 0) else current


def _can_merge(first: ParsedBlock, second: ParsedBlock) -> bool:
    return first.section_path == second.section_path and first.block_type not in {"faq", "legal_clause"} and second.block_type not in {
        "faq",
        "legal_clause",
    }


def _count_tokens(text: str) -> int:
    global _TIKTOKEN_CHECKED, _TIKTOKEN_ENCODING
    if not _TIKTOKEN_CHECKED:
        _TIKTOKEN_CHECKED = True
        try:
            import tiktoken  # type: ignore

            _TIKTOKEN_ENCODING = tiktoken.get_encoding("cl100k_base")
        except Exception:
            _TIKTOKEN_ENCODING = None
    if _TIKTOKEN_ENCODING is not None:
        return len(_TIKTOKEN_ENCODING.encode(text))
    words = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
    return max(1, int(len(words) * 1.15)) if text.strip() else 0


def _extract_critical_tokens(text: str) -> set[str]:
    return {_normalize_token(match.group(0)) for match in CRITICAL_TOKEN_RE.finditer(text) if match.group(0).strip()}


def _embedding_text(metadata: dict, section_path: list[str], content: str, total: int, part_index: int) -> str:
    lines = [
        f"Documento: {metadata.get('source_file', '')}",
        f"Sección: {' > '.join(section_path)}",
    ]
    if total > 1:
        lines.append(f"Fragmento: parte {part_index} de {total}")
    return "\n".join(lines) + "\n\n" + content


def _bm25_text(metadata: dict, section_path: list[str], content: str) -> str:
    prefix = " ".join(
        str(part)
        for part in [metadata.get("source_file", ""), *section_path]
        if part
    )
    return f"{prefix}\n\n{content}".strip()


def _is_title_only(text: str) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return len(lines) == 1 and len(lines[0].split()) <= 8 and not re.search(r"[.:;]", lines[0])


def _title_only(content: str) -> bool:
    lines = [line.strip("# ").strip() for line in content.splitlines() if line.strip()]
    return len(lines) == 1 and len(lines[0].split()) <= 8 and not re.search(r"[.:;]", lines[0])


def _normalize_token(value: str) -> str:
    return re.sub(r"\s+", "", value).strip().lower()
