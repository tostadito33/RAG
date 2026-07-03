from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from src.extraccion_limpieza.metadata import DocumentMetadata, utc_now_iso


class RegistryEntry(BaseModel):
    document_id: str
    source_file: str
    file_hash_sha256: str
    output_dir: str
    security_level: str = "D"
    status: str = "processed"
    processed_at: str = Field(default_factory=utc_now_iso)

    @model_validator(mode="before")
    @classmethod
    def migrate_old_shape(cls, data):
        if isinstance(data, dict):
            data = data.copy()
            data.setdefault("source_file", data.get("source_file_name"))
            security = data.get("security")
            if isinstance(security, dict):
                data.setdefault("security_level", security.get("level", "D"))
            data.setdefault("processed_at", data.get("last_processed_at") or data.get("created_at") or utc_now_iso())
        return data


class DocumentRegistry(BaseModel):
    version: str = "1.0"
    documents: list[RegistryEntry] = Field(default_factory=list)


class RegistryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.registry = self._load()

    def by_hash(self, file_hash_sha256: str) -> RegistryEntry | None:
        return next((entry for entry in self.registry.documents if entry.file_hash_sha256 == file_hash_sha256), None)

    def by_document_id(self, document_id: str) -> RegistryEntry | None:
        return next((entry for entry in self.registry.documents if entry.document_id == document_id), None)

    def upsert(self, entry: RegistryEntry) -> RegistryEntry:
        for index, existing in enumerate(self.registry.documents):
            if existing.file_hash_sha256 == entry.file_hash_sha256:
                if existing.document_id != entry.document_id:
                    entry.document_id = existing.document_id
                self.registry.documents[index] = entry
                return entry
        self.registry.documents.append(entry)
        return entry

    def mark_seen(self, entry: RegistryEntry) -> None:
        self.upsert(entry)

    def update_security(self, entry: RegistryEntry, security) -> RegistryEntry:
        entry.security_level = security.level
        return self.upsert(entry)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp_path.write_text(self.registry.model_dump_json(indent=2), encoding="utf-8")
        os.replace(tmp_path, self.path)

    def _load(self) -> DocumentRegistry:
        if not self.path.exists():
            return DocumentRegistry()
        try:
            return DocumentRegistry.model_validate(json.loads(self.path.read_text(encoding="utf-8")))
        except Exception:
            backup = self.path.with_name(
                f"{self.path.stem}.corrupt_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}{self.path.suffix}"
            )
            shutil.copy2(self.path, backup)
            return DocumentRegistry()


def registry_entry_from_metadata(metadata: DocumentMetadata, status: str | None = None) -> RegistryEntry:
    return RegistryEntry(
        document_id=metadata.document_id,
        source_file=metadata.source_file,
        file_hash_sha256=metadata.file_hash_sha256,
        output_dir=metadata.output_dir,
        security_level=metadata.security.level,
        status=status or metadata.extraction.status,
        processed_at=metadata.extraction.processed_at,
    )

