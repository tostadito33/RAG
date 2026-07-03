from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from src.extraccion_limpieza.security import SecurityMetadata


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ExtractionMetadata(BaseModel):
    model: str
    status: str = "processed"
    processed_at: str = Field(default_factory=utc_now_iso)
    successful_pages: int = 0
    failed_pages: list[int] = Field(default_factory=list)
    prompt_version: str = "page_extraction_v2"

    @model_validator(mode="before")
    @classmethod
    def migrate_old_fields(cls, data):
        if isinstance(data, dict):
            data = data.copy()
            data.setdefault("processed_at", data.get("last_processed_at") or data.get("created_at") or utc_now_iso())
        return data


class CleaningMetadata(BaseModel):
    status: str = "pending"
    cleaned_at: str | None = None
    version: str = "1.0"


class QualityMetadata(BaseModel):
    warnings: list[str] = Field(default_factory=list)
    critical_tokens_preserved: bool = True
    missing_critical_tokens: list[str] = Field(default_factory=list)
    removed_duplicates: list[str] = Field(default_factory=list)
    heading_adjustments: list[dict] = Field(default_factory=list)
    tables_detected: int = 0
    tables_repaired: int = 0
    tables_converted_to_semantic_sections: int = 0
    tables_kept_as_markdown: int = 0
    broken_tables_repaired: int = 0
    empty_tables_removed: int = 0
    visual_noise_removed: int = 0


class DocumentMetadata(BaseModel):
    document_id: str
    source_file: str
    normalized_name: str
    original_path: str
    output_dir: str
    file_hash_sha256: str
    file_size_bytes: int
    page_count: int
    security: SecurityMetadata = Field(default_factory=SecurityMetadata)
    extraction: ExtractionMetadata
    cleaning: CleaningMetadata = Field(default_factory=CleaningMetadata)
    quality: QualityMetadata = Field(default_factory=QualityMetadata)

    @model_validator(mode="before")
    @classmethod
    def migrate_old_shape(cls, data):
        if isinstance(data, dict):
            data = data.copy()
            data.setdefault("source_file", data.get("source_file_name"))
            data.setdefault("normalized_name", Path(str(data.get("source_file") or "documento")).stem)
            data.setdefault("output_dir", data.get("output_dir", ""))
            if "quality" not in data:
                data["quality"] = {}
            if "cleaning" not in data:
                data["cleaning"] = {}
        return data


def document_id_from_hash(file_hash_sha256: str) -> str:
    return f"doc_{file_hash_sha256[:12]}"


def load_document_metadata(path: Path) -> DocumentMetadata | None:
    if not path.exists():
        return None
    return DocumentMetadata.model_validate(json.loads(path.read_text(encoding="utf-8")))


def write_document_metadata(metadata: DocumentMetadata, output_dir: Path) -> Path:
    target = output_dir / "document_metadata.json"
    target.write_text(metadata.model_dump_json(indent=2), encoding="utf-8")
    return target


def markdown_metadata_comments(metadata: DocumentMetadata | None, source_file: str, model: str) -> list[str]:
    if metadata is None:
        return [f"<!-- source_file: {source_file} -->", f"<!-- extraction_model: {model} -->"]
    return [
        f"<!-- document_id: {metadata.document_id} -->",
        f"<!-- source_file: {metadata.source_file} -->",
        f"<!-- file_hash_sha256: {metadata.file_hash_sha256} -->",
        f"<!-- security_level: {metadata.security.level} -->",
        f"<!-- extraction_model: {model} -->",
    ]


def page_document_metadata(metadata: DocumentMetadata) -> dict:
    return {
        "document_id": metadata.document_id,
        "file_hash_sha256": metadata.file_hash_sha256,
        "security": {"level": metadata.security.level},
    }

