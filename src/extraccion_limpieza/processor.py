from __future__ import annotations

import json
import logging
import re
import shutil
from pathlib import Path

from src.extraccion_limpieza.cleaning_report import CleaningReport
from src.config import Settings
from src.extraccion_limpieza.hashing import calculate_sha256
from src.extraccion_limpieza.metadata import (
    CleaningMetadata,
    DocumentMetadata,
    ExtractionMetadata,
    QualityMetadata,
    document_id_from_hash,
    markdown_metadata_comments,
    utc_now_iso,
    write_document_metadata,
)
from src.extraccion_limpieza.openai_client import OpenAIExtractionClient
from src.extraccion_limpieza.pdf_utils import extract_single_page_pdf, list_pdfs, page_count, render_page_to_png, safe_document_slug
from src.extraccion_limpieza.prompts import load_prompt, render_prompt
from src.extraccion_limpieza.registry import RegistryStore, registry_entry_from_metadata
from src.extraccion_limpieza.schemas import PageExtraction
from src.extraccion_limpieza.security import SecurityMetadata, security_from_level
from src.extraccion_limpieza.validation import validate_extraction_result

logger = logging.getLogger(__name__)

FINAL_FILES = {"document_raw.md", "document_limpio.md", "document_metadata.json"}
REMOVED_GENERATED = {
    "pages_json",
    "pages_md",
    "document_final.md",
    "document_structure.json",
    "extraction_report.json",
    "cleaning_report.json",
    "indexable_blocks.json",
}

RAW_PAGE_SPLIT_RE = re.compile(r"(?m)^---\s*$\n\s*<!--\s*page:\s*\d+\s*-->")


class DocumentProcessor:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._openai: OpenAIExtractionClient | None = None

    @property
    def openai(self) -> OpenAIExtractionClient:
        if self._openai is None:
            self._openai = OpenAIExtractionClient(self.settings)
        return self._openai

    def process_all(self, force: bool = False, security_level: str | None = None) -> list[Path]:
        outputs = []
        for pdf_path in list_pdfs(self.settings.pdf_input_dir):
            output = self.process_file(pdf_path, force=force, security_level=security_level)
            if output:
                outputs.append(output)
        return outputs

    def process_file(self, pdf_path: Path, force: bool = False, security_level: str | None = None) -> Path | None:
        pdf_path = pdf_path.resolve()
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)

        print("[HASH] Calculando SHA-256...")
        file_hash = calculate_sha256(pdf_path)
        print(f"[OK] Hash: {file_hash[:12]}...")

        registry = RegistryStore(self.settings.document_registry_path)
        existing = registry.by_hash(file_hash)
        if existing and existing.status == "processed" and self.settings.skip_duplicates and not force:
            print(f"[SKIP] El documento ya fue procesado con el mismo hash. document_id={existing.document_id}")
            return self.settings.project_root / existing.output_dir

        print("[REGISTRY] Documento nuevo. Procesando." if not existing else "[REGISTRY] Reprocesando documento existente.")
        total_pages = page_count(pdf_path)
        output_dir = self.settings.output_dir / safe_document_slug(pdf_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        _remove_intermediate_outputs(output_dir)

        metadata = self._metadata_for(pdf_path, output_dir, file_hash, total_pages, existing, security_level)
        print("[EXTRACT] Extrayendo contenido del PDF...")
        pages, extraction_warnings, failed_pages = self._extract_pages(pdf_path, total_pages)
        extraction_warnings.extend(
            validate_extraction_result(total_pages, len(pages), failed_pages, self.settings.max_failed_page_ratio)
        )

        raw_markdown = _build_raw_markdown(metadata, pages, extraction_warnings)
        raw_path = output_dir / "document_raw.md"
        raw_path.write_text(raw_markdown, encoding="utf-8")
        print("[CLEAN] Generando document_limpio.md canonico con IA...")
        clean_metadata = {
            "document_id": metadata.document_id,
            "source_file": metadata.source_file,
            "file_hash_sha256": metadata.file_hash_sha256,
            "security_level": metadata.security.level,
            "extraction_model": metadata.extraction.model,
        }
        clean_markdown, cleaning_report = self._clean_document(raw_markdown, clean_metadata, pages)
        clean_path = output_dir / "document_limpio.md"
        clean_path.write_text(clean_markdown, encoding="utf-8")

        print("[METADATA] Guardando metadatos del documento...")
        metadata.extraction.status = "processed" if not extraction_warnings else "processed_with_warnings"
        metadata.extraction.processed_at = utc_now_iso()
        metadata.extraction.successful_pages = len(pages)
        metadata.extraction.failed_pages = failed_pages
        metadata.cleaning = CleaningMetadata(status="processed", cleaned_at=utc_now_iso(), version="2.0")
        metadata.quality = QualityMetadata(
            warnings=extraction_warnings + cleaning_report.warnings,
            critical_tokens_preserved=not cleaning_report.missing_critical_tokens,
            missing_critical_tokens=cleaning_report.missing_critical_tokens,
            heading_adjustments=[adjustment.model_dump(by_alias=True) for adjustment in cleaning_report.heading_adjustments],
            tables_detected=cleaning_report.tables_detected,
            tables_repaired=cleaning_report.broken_tables_repaired,
            tables_converted_to_semantic_sections=cleaning_report.tables_converted_to_semantic_sections,
            tables_kept_as_markdown=cleaning_report.tables_kept_as_markdown,
            broken_tables_repaired=cleaning_report.broken_tables_repaired,
            visual_noise_removed=len(cleaning_report.decorative_elements_removed),
        )
        write_document_metadata(metadata, output_dir)
        registry.upsert(registry_entry_from_metadata(metadata, status=metadata.extraction.status))
        registry.save()
        _remove_intermediate_outputs(output_dir)

        print(f"[OK] Generado {raw_path}")
        print(f"[OK] Generado {clean_path}")
        print(f"[OK] Generado {output_dir / 'document_metadata.json'}")
        print("[DONE] Documento procesado correctamente.")
        return output_dir

    def _extract_pages(self, pdf_path: Path, total_pages: int) -> tuple[list[PageExtraction], list[str], list[int]]:
        pages = []
        warnings = []
        failed_pages = []
        previous_titles: list[str] = []
        for page_number in range(1, total_pages + 1):
            try:
                page = self._extract_page(pdf_path, page_number, total_pages, previous_titles)
                previous_titles.extend(page.title_candidates[:3])
                pages.append(page)
            except Exception as exc:
                warning = f"Pagina {page_number}: {exc}"
                logger.exception("Fallo extrayendo pagina %s de %s", page_number, pdf_path.name)
                warnings.append(warning)
                failed_pages.append(page_number)
        return pages, warnings, failed_pages

    def _extract_page(self, pdf_path: Path, page_number: int, total_pages: int, previous_titles: list[str]) -> PageExtraction:
        prompt_template = load_prompt(self.settings.page_prompt_path)
        prompt = render_prompt(
            prompt_template,
            document_name=pdf_path.name,
            page_number=page_number,
            total_pages=total_pages,
            document_context="",
            previous_titles=", ".join(previous_titles[-20:]) or "N/A",
        )
        prompt += "\n\nSchema JSON esperado:\n" + json.dumps(PageExtraction.model_json_schema(), ensure_ascii=False)
        if self.settings.extraction_mode == "page_pdf":
            return self.openai.extract_page_from_pdf(prompt, extract_single_page_pdf(pdf_path, page_number))
        return self.openai.extract_page_from_image(
            prompt,
            render_page_to_png(pdf_path, page_number, self.settings.page_render_dpi),
        )

    def _clean_document(
        self,
        raw_markdown: str,
        clean_metadata: dict[str, str],
        pages: list[PageExtraction],
    ) -> tuple[str, CleaningReport]:
        report = CleaningReport(cleaning_version="2.0")
        report.document_id = clean_metadata.get("document_id")
        report.source_file = clean_metadata.get("source_file")

        if len(raw_markdown) <= self.settings.cleaning_single_pass_max_chars:
            clean_markdown = self._canonicalize_raw_markdown(raw_markdown, clean_metadata, pages)
            return clean_markdown, report

        batches = _split_raw_markdown_batches(raw_markdown, self.settings.cleaning_batch_max_chars)
        logger.info(
            "Documento grande detectado para limpieza: %s caracteres en %s batches.",
            len(raw_markdown),
            len(batches),
        )
        cleaned_batches = []
        for index, batch in enumerate(batches, start=1):
            logger.info("Limpiando batch %s/%s (%s caracteres).", index, len(batches), len(batch))
            batch_prompt = _batch_context(batch, index, len(batches))
            cleaned_batches.append(self._canonicalize_raw_markdown(batch_prompt, clean_metadata, pages))

        clean_markdown = _join_cleaned_batches(cleaned_batches, clean_metadata)
        return clean_markdown, report

    def _canonicalize_raw_markdown(
        self,
        raw_markdown: str,
        clean_metadata: dict[str, str],
        pages: list[PageExtraction],
    ) -> str:
        prompt_template = load_prompt(self.settings.structure_prompt_path)
        prompt = render_prompt(
            prompt_template,
            document_name=clean_metadata.get("source_file", ""),
            document_type=_estimate_document_type(pages),
            document_raw_markdown=raw_markdown,
        )
        return self.openai.canonicalize_document(prompt)

    def _metadata_for(
        self,
        pdf_path: Path,
        output_dir: Path,
        file_hash: str,
        total_pages: int,
        existing,
        security_level: str | None,
    ) -> DocumentMetadata:
        security = security_from_level(security_level or (existing.security_level if existing else self.settings.default_security_level))
        return DocumentMetadata(
            document_id=existing.document_id if existing else document_id_from_hash(file_hash),
            source_file=pdf_path.name,
            normalized_name=safe_document_slug(pdf_path),
            original_path=_relative_path(pdf_path, self.settings.project_root),
            output_dir=_relative_path(output_dir, self.settings.project_root),
            file_hash_sha256=file_hash,
            file_size_bytes=pdf_path.stat().st_size,
            page_count=total_pages,
            security=security,
            extraction=ExtractionMetadata(model=self.settings.extraction_model, status="processing", processed_at=utc_now_iso()),
        )


def _build_raw_markdown(metadata: DocumentMetadata, pages: list[PageExtraction], warnings: list[str]) -> str:
    parts = [
        *markdown_metadata_comments(metadata, metadata.source_file, metadata.extraction.model),
        "",
        f"# Documento: {Path(metadata.source_file).stem}",
        "",
    ]
    for page in pages:
        parts.extend(
            [
                "---",
                "",
                f"<!-- page: {page.page_number} -->",
                f"<!-- page_type: {page.page_type} -->",
                "",
                page.page_markdown.strip(),
                "",
            ]
        )
    if warnings:
        parts.extend(["---", "", "## Advertencias de extracciÃ³n", ""])
        parts.extend(f"- {warning}" for warning in warnings)
    return "\n".join(parts).rstrip() + "\n"


def _split_raw_markdown_batches(raw_markdown: str, max_chars: int) -> list[str]:
    max_chars = max(10_000, max_chars)
    header, page_sections = _raw_header_and_page_sections(raw_markdown)
    if not page_sections:
        return _split_text_by_chars(raw_markdown, max_chars)

    batches: list[str] = []
    current: list[str] = []
    current_len = len(header)
    for section in page_sections:
        section_len = len(section)
        if current and current_len + section_len > max_chars:
            batches.append((header + "\n\n" + "\n\n".join(current)).strip() + "\n")
            current = [section]
            current_len = len(header) + section_len
            continue
        current.append(section)
        current_len += section_len
    if current:
        batches.append((header + "\n\n" + "\n\n".join(current)).strip() + "\n")
    return batches


def _raw_header_and_page_sections(raw_markdown: str) -> tuple[str, list[str]]:
    matches = list(RAW_PAGE_SPLIT_RE.finditer(raw_markdown))
    if not matches:
        return "", []
    header = raw_markdown[: matches[0].start()].strip()
    sections = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(raw_markdown)
        sections.append(raw_markdown[match.start() : end].strip())
    return header, sections


def _split_text_by_chars(text: str, max_chars: int) -> list[str]:
    paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]
    batches: list[str] = []
    current: list[str] = []
    current_len = 0
    for paragraph in paragraphs:
        paragraph_len = len(paragraph)
        if current and current_len + paragraph_len > max_chars:
            batches.append("\n\n".join(current).strip() + "\n")
            current = [paragraph]
            current_len = paragraph_len
        else:
            current.append(paragraph)
            current_len += paragraph_len
    if current:
        batches.append("\n\n".join(current).strip() + "\n")
    return batches or [text]


def _batch_context(batch: str, batch_index: int, total_batches: int) -> str:
    return (
        f"<!-- cleaning_batch: {batch_index}/{total_batches} -->\n"
        "Este fragmento pertenece a un documento largo. Limpia solo el contenido de este batch, "
        "manteniendo titulos y contexto suficientes para que despues pueda concatenarse con otros batches. "
        "No inventes introducciones globales ni cierres globales.\n\n"
        f"{batch}"
    )


def _join_cleaned_batches(cleaned_batches: list[str], clean_metadata: dict[str, str]) -> str:
    parts = []
    for index, batch in enumerate(cleaned_batches, start=1):
        cleaned = batch.strip()
        if not cleaned:
            continue
        if index > 1:
            cleaned = _downgrade_leading_h1(cleaned)
        parts.append(cleaned)
    if not parts:
        title = Path(clean_metadata.get("source_file") or "documento").stem
        return f"# {title}\n"
    return "\n\n".join(parts).rstrip() + "\n"


def _downgrade_leading_h1(markdown: str) -> str:
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        if line.startswith("# ") and not line.startswith("## "):
            lines[index] = "#" + line
        break
    return "\n".join(lines).strip()


def _estimate_document_type(pages: list[PageExtraction]) -> str:
    counts: dict[str, int] = {}
    for page in pages:
        counts[page.page_type] = counts.get(page.page_type, 0) + 1
    if not counts:
        return "unknown"
    return max(counts.items(), key=lambda item: item[1])[0]


def _remove_intermediate_outputs(output_dir: Path) -> None:
    for name in REMOVED_GENERATED:
        path = output_dir / name
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


def _relative_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)

