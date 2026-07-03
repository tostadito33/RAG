from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from src.extraccion_limpieza.cleaning_report import CleaningReport, HeadingAdjustment

CLEANING_VERSION = "1.0"
COMMENT_RE = re.compile(r"^\s*<!--\s*(.*?)\s*-->\s*$")
COMMENT_KV_RE = re.compile(r"^\s*<!--\s*([^:]+):\s*(.*?)\s*-->\s*$")
HEADING_RE = re.compile(r"^(#{1,6})(?!#)\s*(.+?)\s*$")
MAIN_NUMERIC_HEADING_RE = re.compile(r"^\d+(?:\s*[.-]){1,2}\s+\S")
SUB_NUMERIC_HEADING_RE = re.compile(r"^\d+(?:\.\d+)+(?:\s*[.-]){0,2}\s+\S")
ANNEX_HEADING_RE = re.compile(r"(?i)^ANEXO\s+(?:[IVXLCDM]+|\d+)\b")
CLAUSE_HEADING_RE = re.compile(r"(?i)^CL(?:[ÁA]|Ã)USULA\s+\S")
ROMAN_FORM_HEADING_RE = re.compile(r"(?i)^[IVXLCDM]+\.\s+\S")
QUESTION_HEADING_RE = re.compile(r"^[¿Â?]")
TABLE_LINE_RE = re.compile(r"^\s*\|.*\|\s*$")
FOOTER_PAGE_RE = re.compile(r"^(?P<base>.+?)[\s|.-]+(?P<page>\d{1,4})$")
CRITICAL_TOKEN_RE = re.compile(
    r"(?ix)"
    r"\b[\w.+-]+@[\w.-]+\.\w+\b|"
    r"https?://[^\s)>\"]+|www\.[^\s)>\"]+|"
    r"\b(?:usuario|user|username|login|password|pass|contrase(?:ñ|n)a|pwd)\s*[:=]\s*[^\s,;]+|"
    r"\b(?:[A-Za-z]:\\[^\n\r\t<>|]+|\\\\[A-Za-z0-9_.-]+\\[^\n\r\t<>|]+|/[A-Za-z0-9_./-]{3,})|"
    r"\b(?:python|pip|npm|node|git|docker|kubectl|curl|wget|ssh|scp|powershell|cmd)\s+[^`\n\r]+|"
    r"\b[A-Z_][A-Z0-9_]{2,}\s*=\s*[^\s,;]+|"
    r"\b\d+(?:[.,]\d+)?\s?%|"
    r"\b\d+(?:[.,]\d+)?\s?(?:EUR|€|euros?)|"
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|"
    r"\b(?:art(?:iculo|\.?)|ley|real\s+decreto|rgpd|lopdgdd)\s+[A-Za-z0-9./-]+|"
    r"\b[A-Z]{2,}(?:_[A-Z0-9]+){2,}\b|"
    r"\bv?\d+(?:\.\d+){1,}\b|"
    r"\b(?:\+?\d[\d\s().-]{7,}\d)\b"
)
RELEVANT_VISUAL_RE = re.compile(r"(?i)\b(captura|software|diagrama|gr[aÃ¡]fico|infograf[iÃ­]a|esquema|organigrama|tabla visual|interfaz|panel|dashboard)\b")
DECORATIVE_TEXT_RE = re.compile(r"(?i)^\s*(logo|logotipo|iconos? de redes|formas? decorativas?|elemento decorativo|imagen decorativa|foto decorativa)\b")


@dataclass
class CleaningOptions:
    force: bool = False
    keep_visual_descriptions: bool = False
    drop_decorative: bool = False
    emit_blocks: bool = False


@dataclass
class CleanContext:
    metadata: dict[str, Any]
    structure: dict[str, Any] | None
    repeated_headers: set[str] = field(default_factory=set)
    repeated_footers: set[str] = field(default_factory=set)
    child_heading_levels: dict[str, int] = field(default_factory=dict)
    document_title: str = ""


@dataclass
class LineState:
    current_page: int | None = None
    previous_visual_comment: dict[str, str] | None = None
    h1_count: int = 0


@dataclass
class TableCleanResult:
    lines: list[str]
    table_type: str
    converted: bool = False
    kept: bool = False
    repaired: bool = False


def clean_markdown_for_indexing(
    markdown: str,
    metadata: dict[str, Any],
    structure: dict[str, Any] | None = None,
) -> tuple[str, CleaningReport]:
    context = _build_context(metadata, structure)
    critical_before = extract_critical_tokens(_strip_all_html_comments(markdown))
    cleaned_body, report = _clean_markdown_body(markdown, context, CleaningOptions())
    cleaned_body = _normalize_spacing(cleaned_body)
    critical_after = extract_critical_tokens(cleaned_body)
    report.document_id = metadata.get("document_id")
    report.source_file = metadata.get("source_file")
    report.critical_tokens_before = len(critical_before)
    report.critical_tokens_after = len(critical_after)
    report.missing_critical_tokens = sorted(critical_before - critical_after)
    if report.missing_critical_tokens:
        report.warnings.append("Se han detectado tokens criticos presentes en raw que no aparecen en limpio.")
    return cleaned_body.rstrip() + "\n", report


def parse_document_metadata(markdown: str, metadata_path: Any | None) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    if metadata_path and metadata_path.exists():
        raw = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata.update(
            {
                "document_id": raw.get("document_id"),
                "source_file": raw.get("source_file") or raw.get("source_file_name"),
                "file_hash_sha256": raw.get("file_hash_sha256"),
                "security_level": (raw.get("security") or {}).get("level"),
                "extraction_model": (raw.get("extraction") or {}).get("model"),
            }
        )
    for line in markdown.splitlines()[:30]:
        match = COMMENT_KV_RE.match(line)
        if not match:
            if line.strip() and not COMMENT_RE.match(line):
                break
            continue
        key = match.group(1).strip()
        value = match.group(2).strip()
        if key in {"document_id", "source_file", "file_hash_sha256", "security_level", "extraction_model"}:
            metadata.setdefault(key, value)
    metadata["cleaned_at"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    metadata["cleaning_version"] = CLEANING_VERSION
    return metadata


def extract_critical_tokens(text: str) -> set[str]:
    return {_normalize_token(match.group(0)) for match in CRITICAL_TOKEN_RE.finditer(text) if match.group(0).strip()}


def validate_critical_tokens_preserved(raw_text: str, clean_text: str) -> list[str]:
    raw_tokens = extract_critical_tokens(_strip_all_html_comments(raw_text))
    clean_tokens = extract_critical_tokens(clean_text)
    return sorted(raw_tokens - clean_tokens)


def _clean_markdown_body(markdown: str, context: CleanContext, options: CleaningOptions) -> tuple[str, CleaningReport]:
    report = CleaningReport(cleaning_version=CLEANING_VERSION)
    state = LineState()
    output: list[str] = []
    in_front_metadata = True
    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = _fix_heading_spacing(lines[index].rstrip())
        stripped = line.strip()

        if in_front_metadata:
            if not stripped or COMMENT_RE.match(stripped):
                index += 1
                continue
            in_front_metadata = False

        if stripped == "---":
            index += 1
            continue

        comment = _parse_comment(stripped)
        if comment is not None:
            _handle_comment(comment, output, state, report)
            index += 1
            continue

        if _is_table_line(stripped):
            table_lines, consumed = _collect_table(lines, index)
            table_result = _clean_table_lines(table_lines)
            output.extend(table_result.lines)
            report.tables_detected += 1
            report.table_classifications.append({"type": table_result.table_type})
            if table_result.converted:
                report.tables_converted_to_semantic_sections += 1
            if table_result.kept:
                report.tables_kept_as_markdown += 1
            if table_result.repaired:
                report.broken_tables_repaired += 1
            index += consumed
            continue

        if _should_remove_page_number(stripped, state.current_page):
            report.removed_page_numbers.append(stripped)
            index += 1
            continue

        if _is_repeated_footer_or_header(stripped, state.current_page, context):
            report.removed_footers.append(stripped)
            index += 1
            continue

        if _is_decorative_visual_line(stripped, state, context, options):
            report.decorative_elements_removed.append(stripped)
            state.previous_visual_comment = None
            index += 1
            continue

        heading = HEADING_RE.match(stripped)
        if heading:
            adjusted = _normalize_heading(stripped, context, report)
            if adjusted.startswith("# "):
                state.h1_count += 1
                if state.h1_count > 1:
                    demoted = "## " + adjusted[2:].strip()
                    report.heading_adjustments.append(
                        HeadingAdjustment.model_validate(
                            {"from": adjusted, "to": demoted, "reason": "Se conserva un unico titulo principal H1"}
                        )
                    )
                    adjusted = demoted
            output.append(adjusted)
            index += 1
            continue

        if state.previous_visual_comment and RELEVANT_VISUAL_RE.search(stripped):
            report.visual_elements_kept.append(stripped)
        state.previous_visual_comment = None
        output.append(line)
        index += 1

    return "\n".join(output), report


def _handle_comment(comment: dict[str, str], output: list[str], state: LineState, report: CleaningReport) -> None:
    key = comment["key"]
    value = comment["value"]
    if key == "page":
        state.current_page = _safe_int(value)
        output.append(f"<!-- page: {value} -->")
        return
    report.removed_html_comments += 1
    if key in {"footer", "header", "removed_footer"}:
        report.removed_footers.append(value)
    elif key == "visual_element":
        state.previous_visual_comment = _parse_visual_comment(value)
        visual_type = state.previous_visual_comment.get("type", "")
        relevance = state.previous_visual_comment.get("relevance", "")
        description = state.previous_visual_comment.get("description", value)
        if visual_type in {"logo", "decorative"} or relevance == "low":
            report.decorative_elements_removed.append(description)
        else:
            report.visual_elements_kept.append(description)


def _parse_comment(line: str) -> dict[str, str] | None:
    match = COMMENT_KV_RE.match(line)
    if not match:
        return {"key": "html_comment", "value": line} if COMMENT_RE.match(line) else None
    return {"key": match.group(1).strip(), "value": match.group(2).strip()}


def _parse_visual_comment(value: str) -> dict[str, str]:
    parts = [part.strip() for part in value.split("|")]
    data = {"type": parts[0] if parts else ""}
    for part in parts[1:]:
        if ":" in part:
            key, raw_value = part.split(":", 1)
            data[key.strip()] = raw_value.strip()
    return data


def _build_context(metadata: dict[str, Any], structure: dict[str, Any] | None) -> CleanContext:
    context = CleanContext(metadata=metadata, structure=structure)
    context.document_title = str((structure or {}).get("document_title") or "")
    if structure:
        context.repeated_headers = {str(item).strip() for item in structure.get("repeated_headers", []) if str(item).strip()}
        context.repeated_footers = {str(item).strip() for item in structure.get("repeated_footers", []) if str(item).strip()}
        for section in structure.get("sections", []):
            for child in section.get("children", []):
                title = str(child.get("title", "")).strip()
                level = int(child.get("level", 3) or 3)
                if title:
                    context.child_heading_levels[_normalize_heading_text(title)] = max(3, min(6, level))
    return context


def _normalize_heading(line: str, context: CleanContext, report: CleaningReport) -> str:
    match = HEADING_RE.match(line)
    if not match:
        return line
    hashes, title = match.group(1), match.group(2).strip()
    level = len(hashes)
    title = _normalize_numbered_heading_title(title)
    desired = _desired_heading_level(title, context, level)
    if desired and desired != level:
        new_line = f"{'#' * desired} {title}"
        report.heading_adjustments.append(
            HeadingAdjustment.model_validate(
                {"from": line, "to": new_line, "reason": "Jerarquia semantica normalizada para RAG"}
            )
        )
        return new_line
    return f"{'#' * level} {title}"


def _desired_heading_level(title: str, context: CleanContext, current_level: int) -> int | None:
    explicit = context.child_heading_levels.get(_normalize_heading_text(title))
    if explicit and explicit != current_level:
        return explicit
    if current_level <= 3:
        return None
    if SUB_NUMERIC_HEADING_RE.match(title):
        return 3
    if (
        MAIN_NUMERIC_HEADING_RE.match(title)
        or ANNEX_HEADING_RE.match(title)
        or CLAUSE_HEADING_RE.match(title)
        or ROMAN_FORM_HEADING_RE.match(title)
        or QUESTION_HEADING_RE.match(title)
    ):
        return 2
    return None


def _is_repeated_footer_or_header(line: str, page: int | None, context: CleanContext) -> bool:
    if not line or len(line) > 120 or _looks_like_document_code(line):
        return False
    if line in context.repeated_headers or line in context.repeated_footers:
        return True
    for pattern in context.repeated_footers:
        if "{page}" in pattern:
            regex = re.escape(pattern).replace(r"\{page\}", r"\d{1,4}")
            if re.fullmatch(regex, line):
                return True
    match = FOOTER_PAGE_RE.match(line)
    if match and (page is None or match.group("page") == str(page)):
        base = match.group("base").strip()
        return "|" in base or base.isupper()
    return False


def _is_decorative_visual_line(line: str, state: LineState, context: CleanContext, options: CleaningOptions) -> bool:
    if not line or HEADING_RE.match(line) or _looks_like_document_code(line):
        return False
    if state.previous_visual_comment:
        visual_type = state.previous_visual_comment.get("type", "")
        relevance = state.previous_visual_comment.get("relevance", "")
        if RELEVANT_VISUAL_RE.search(line) and options.keep_visual_descriptions:
            return False
        if visual_type in {"logo", "decorative"} or relevance == "low":
            if len(line) < 140:
                return True
    if DECORATIVE_TEXT_RE.search(line) and not RELEVANT_VISUAL_RE.search(line):
        return True
    title = context.document_title.strip()
    if title and line.lower() == title.lower() and len(line) < 80:
        return True
    return False


def _should_remove_page_number(line: str, page: int | None) -> bool:
    return bool(page and line == str(page))


def _collect_table(lines: list[str], start: int) -> tuple[list[str], int]:
    table_lines = []
    index = start
    while index < len(lines) and (_is_table_line(lines[index].strip()) or not lines[index].strip()):
        if lines[index].strip():
            table_lines.append(lines[index].rstrip())
        index += 1
    return table_lines, max(1, index - start)


def _clean_table_lines(lines: list[str]) -> TableCleanResult:
    if not lines:
        return TableCleanResult(lines=[], table_type="empty_form_table", repaired=True)
    table_type = _classify_table(lines)
    if table_type == "responsibility_table":
        return TableCleanResult(lines=_responsibility_table_to_sections(lines), table_type=table_type, converted=True)
    if table_type == "definition_table":
        return TableCleanResult(lines=_definition_table_to_sections(lines), table_type=table_type, converted=True)
    if table_type in {"key_value_table", "form_table", "empty_form_table"}:
        return TableCleanResult(
            lines=_table_rows_to_field_list(_data_lines(lines)),
            table_type=table_type,
            converted=True,
            repaired=table_type == "empty_form_table",
        )
    if table_type in {"broken_table", "decorative_or_layout_table"}:
        repaired = _table_rows_to_field_list(_data_lines(lines))
        return TableCleanResult(lines=repaired, table_type=table_type, converted=bool(repaired), repaired=True)
    cleaned = []
    for line in lines:
        cells = _table_cells(line)
        if not any(cells):
            continue
        cleaned.append("| " + " | ".join(cells) + " |")
    return TableCleanResult(lines=cleaned, table_type=table_type, kept=True)


def _classify_table(lines: list[str]) -> str:
    rows = [_table_cells(line) for line in lines if _table_cells(line)]
    if not rows:
        return "empty_form_table"
    if _row_is_separator(rows[0]):
        return "broken_table"
    headers, data_rows = _table_headers_and_rows(lines)
    normalized_headers = [_normalize_table_text(header) for header in headers]
    if _has_any(normalized_headers, ["responsabilidad", "responsibility"]) and _has_any(normalized_headers, ["tarea", "funcion"]):
        return "responsibility_table"
    if _has_any(normalized_headers, ["competencia", "concepto"]) and _has_any(normalized_headers, ["definicion", "definici n", "descripcion"]):
        return "definition_table"
    if len(headers) == 2 and _normalize_table_text(headers[0]) in {"n", "no", "nÂº", "numero"}:
        return "informational_table"
    if len(headers) == 2 and data_rows and _looks_like_key_value_rows(data_rows):
        return "key_value_table"
    if _looks_like_empty_form(headers, data_rows):
        return "empty_form_table"
    if _looks_like_form_table(headers, data_rows):
        return "form_table"
    if not headers or all(not header for header in normalized_headers):
        return "broken_table"
    if _looks_like_layout_table(headers, data_rows):
        return "decorative_or_layout_table"
    return "informational_table"


def _table_headers_and_rows(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    if len(lines) >= 2 and _row_is_separator(_table_cells(lines[1])):
        return _table_cells(lines[0]), [_table_cells(line) for line in lines[2:] if not _row_is_separator(_table_cells(line))]
    first_cells = _table_cells(lines[0])
    if _row_is_separator(first_cells):
        return [], [_table_cells(line) for line in lines[1:] if not _row_is_separator(_table_cells(line))]
    return first_cells, [_table_cells(line) for line in lines[1:] if not _row_is_separator(_table_cells(line))]


def _data_lines(lines: list[str]) -> list[str]:
    if len(lines) >= 2 and _row_is_separator(_table_cells(lines[1])):
        return lines[2:] if any(any(cell.strip() for cell in _table_cells(line)) for line in lines[2:]) else [lines[0]]
    if lines and _row_is_separator(_table_cells(lines[0])):
        return lines[1:]
    return lines


def _responsibility_table_to_sections(lines: list[str]) -> list[str]:
    headers, rows = _table_headers_and_rows(lines)
    index = _column_index(headers)
    num_idx = _find_column(index, ["n", "no", "nÂº", "numero"])
    responsibility_idx = _find_column(index, ["responsabilidad", "responsibility"])
    code_idx = _find_column(index, ["cod", "codigo"])
    task_idx = _find_column(index, ["tarea", "funcion", "actividad"])
    knowledge_idx = _find_column(index, ["conocimiento", "conocimientos especificos"])
    groups: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for row in rows:
        number = _cell(row, num_idx)
        name = _cell(row, responsibility_idx)
        if number or name or current is None:
            current = {"number": number, "name": name, "knowledge": [], "tasks": []}
            groups.append(current)
        knowledge = _cell(row, knowledge_idx)
        if knowledge and knowledge not in current["knowledge"]:
            current["knowledge"].append(knowledge)
        code = _cell(row, code_idx)
        task = _cell(row, task_idx)
        if code or task:
            current["tasks"].append((code, task))
    output = ["## Responsabilidades del puesto"]
    for group in groups:
        title = " ".join(part for part in [group["number"].rstrip("."), group["name"]] if part).strip()
        if title:
            output.extend(["", f"### {title}"])
        for knowledge in group["knowledge"]:
            output.append(f"**Conocimientos especÃ­ficos:** {knowledge}")
        for code, task in group["tasks"]:
            if code and task:
                output.append(f"- **{code}** {task}")
            elif task:
                output.append(f"- {task}")
            elif code:
                output.append(f"- **{code}**")
    return output


def _definition_table_to_sections(lines: list[str]) -> list[str]:
    headers, rows = _table_headers_and_rows(lines)
    index = _column_index(headers)
    name_idx = _find_column(index, ["competencia", "concepto", "item", "nombre"])
    definition_idx = _find_column(index, ["definicion", "definici n", "descripcion"])
    selected_idx = _find_column(index, ["seleccionada", "elec", "x"])
    output: list[str] = []
    for row in rows:
        name = _cell(row, name_idx)
        definition = _cell(row, definition_idx)
        selected = _cell(row, selected_idx)
        if not name and not definition:
            continue
        output.extend(["", f"### {name or 'Concepto'}"])
        if definition:
            output.append(f"**DefiniciÃ³n:** {definition}")
        if selected:
            output.append(f"**Seleccionada:** {_selected_value(selected)}")
    return output


def _table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _row_is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells if cell.strip())


def _table_rows_to_field_list(lines: list[str]) -> list[str]:
    output = []
    for line in lines:
        cells = _table_cells(line)
        if not any(cells):
            continue
        if len(cells) >= 2:
            label = cells[0].strip()
            value = " | ".join(cell for cell in cells[1:] if cell.strip())
            if label:
                output.append(f"- {label}: {value}".rstrip())
        elif cells[0].strip():
            output.append(f"- {cells[0].strip()}:")
    return output


def _column_index(headers: list[str]) -> dict[str, int]:
    return {_normalize_table_text(header): index for index, header in enumerate(headers)}


def _find_column(index: dict[str, int], candidates: list[str]) -> int | None:
    normalized_candidates = [_normalize_table_text(candidate) for candidate in candidates]
    for header, column in index.items():
        if any(candidate == header or candidate in header for candidate in normalized_candidates):
            return column
    return None


def _cell(row: list[str], index: int | None) -> str:
    if index is None or index >= len(row):
        return ""
    return row[index].strip()


def _has_any(values: list[str], needles: list[str]) -> bool:
    normalized_needles = [_normalize_table_text(needle) for needle in needles]
    return any(any(needle in value for needle in normalized_needles) for value in values)


def _looks_like_key_value_rows(rows: list[list[str]]) -> bool:
    meaningful = [row for row in rows if any(cell.strip() for cell in row)]
    if not meaningful:
        return False
    return sum(1 for row in meaningful if len(row) >= 2 and row[0].strip()) / len(meaningful) >= 0.7


def _looks_like_empty_form(headers: list[str], rows: list[list[str]]) -> bool:
    if not headers:
        return False
    cells = [cell for row in rows for cell in row]
    if not cells:
        return True
    empty_ratio = sum(1 for cell in cells if not cell.strip()) / len(cells)
    return empty_ratio >= 0.5 and _looks_like_form_table(headers, rows)


def _looks_like_form_table(headers: list[str], rows: list[list[str]]) -> bool:
    normalized = [_normalize_table_text(header) for header in headers]
    form_words = ["nombre", "fecha", "firma", "solicitud", "datos", "direccion", "telefono", "email", "persona", "puesto"]
    return _has_any(normalized, form_words) or any(len(row) <= 3 and row and row[0].strip().endswith(":") for row in rows)


def _looks_like_layout_table(headers: list[str], rows: list[list[str]]) -> bool:
    normalized = [_normalize_table_text(header) for header in headers]
    layout_words = ["logo", "imagen", "icono", "espacio", "decorativo"]
    return _has_any(normalized, layout_words) and not any(_contains_critical_token(cell) for row in rows for cell in row)


def _contains_critical_token(value: str) -> bool:
    return bool(CRITICAL_TOKEN_RE.search(value))


def _selected_value(value: str) -> str:
    normalized = _normalize_table_text(value)
    return "Sí" if normalized in {"x", "si", "sí", "sã", "s", "yes", "true", "1"} else value


def _normalize_table_text(value: str) -> str:
    try:
        value = value.encode("latin1").decode("utf-8")
    except UnicodeError:
        pass
    normalized = unicodedata.normalize("NFKD", value)
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9Âº]+", " ", without_accents)).strip().lower()


def _yaml_frontmatter(metadata: dict[str, Any]) -> str:
    keys = [
        "document_id",
        "source_file",
        "file_hash_sha256",
        "security_level",
        "extraction_model",
        "cleaned_at",
        "cleaning_version",
    ]
    lines = ["---"]
    for key in keys:
        value = metadata.get(key)
        if value is not None:
            lines.append(f"{key}: {_yaml_scalar(str(value))}")
    lines.append("---")
    return "\n".join(lines)


def _yaml_scalar(value: str) -> str:
    if not value or re.search(r"[:#\n\r]|^\s|\s$|^\d+(?:\.\d+)*$", value):
        return json.dumps(value, ensure_ascii=False)
    return value


def _normalize_spacing(markdown: str) -> str:
    lines = [line.rstrip() for line in markdown.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"\n(\s*[-*+]\s+[^\n]+)\n{2,}(?=\s*[-*+]\s+)", r"\n\1\n", text)
    return text.strip() + "\n"


def _strip_all_html_comments(markdown: str) -> str:
    return "\n".join(line for line in markdown.splitlines() if COMMENT_RE.match(line.strip()) is None)


def _fix_heading_spacing(line: str) -> str:
    return re.sub(r"^(#{1,6})([^\s#])", r"\1 \2", line)


def _normalize_numbered_heading_title(title: str) -> str:
    title = re.sub(r"^(\d+(?:\.\d+)*(?:\s*[.-]){1,2})\s*(?=\S)", r"\1 ", title.strip())
    return re.sub(r"\s+", " ", title)


def _is_table_line(line: str) -> bool:
    return bool(TABLE_LINE_RE.match(line))


def _looks_like_document_code(line: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{2,}(?:_[A-Z0-9]+){2,}", line.strip()))


def _normalize_heading_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _normalize_token(value: str) -> str:
    return re.sub(r"\s+", "", value).strip().lower()


def _safe_int(value: str) -> int | None:
    try:
        return int(value)
    except ValueError:
        return None

