from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz

from src.config import Settings
from src.extraccion_limpieza.hashing import calculate_sha256
from src.extraccion_limpieza.metadata import ExtractionMetadata, DocumentMetadata, utc_now_iso
from src.extraccion_limpieza.registry import RegistryStore, registry_entry_from_metadata
from src.extraccion_limpieza.security import security_from_level


class MetadataRegistryTests(unittest.TestCase):
    def test_identical_files_have_same_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.pdf"
            second = Path(tmp) / "b.pdf"
            first.write_bytes(b"same bytes")
            second.write_bytes(b"same bytes")

            self.assertEqual(calculate_sha256(first), calculate_sha256(second))

    def test_invalid_security_level_raises_clear_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "Nivel de seguridad invalido"):
            security_from_level("secret")

    def test_registry_atomic_write_keeps_existing_file_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            registry_path = Path(tmp) / "document_registry.json"
            registry_path.write_text('{"version":"1.0","documents":[]}', encoding="utf-8")
            store = RegistryStore(registry_path)
            metadata = _metadata(Path(tmp), "hash_a")
            store.upsert(registry_entry_from_metadata(metadata))

            with patch("src.extraccion_limpieza.registry.os.replace", side_effect=OSError("simulated failure")):
                with self.assertRaises(OSError):
                    store.save()

            self.assertEqual(json.loads(registry_path.read_text(encoding="utf-8")), {"version": "1.0", "documents": []})

    def test_registry_updates_from_new_metadata_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            settings = _settings(root)
            metadata = _metadata(root, "abc123")
            store = RegistryStore(settings.document_registry_path)
            store.upsert(registry_entry_from_metadata(metadata))
            store.save()
            payload = json.loads(settings.document_registry_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["documents"][0]["source_file"], "doc.pdf")
            self.assertEqual(payload["documents"][0]["security_level"], "D")


def _settings(root: Path) -> Settings:
    return Settings(
        project_root=root,
        openai_api_key="",
        extraction_model="test-model",
        pdf_input_dir=root / "PDFs",
        output_dir=root / "outputs",
        page_render_dpi=72,
        max_retries=1,
        request_timeout=1,
        extraction_mode="page_image",
        page_prompt_path=root / "prompts" / "page_extraction_prompt.txt",
        structure_prompt_path=root / "prompts" / "document_structure_prompt.txt",
        max_failed_page_ratio=0.5,
        default_security_level="D",
        document_registry_path=root / "outputs" / "document_registry.json",
        skip_duplicates=True,
    )


def _metadata(root: Path, digest: str, output_dir: Path | None = None, source_file_name: str = "doc.pdf") -> DocumentMetadata:
    now = utc_now_iso()
    output = output_dir or root / "outputs" / "doc"
    return DocumentMetadata(
        document_id=f"doc_{digest[:12]}",
        source_file=source_file_name,
        original_path=f"PDFs/{source_file_name}",
        normalized_name="doc",
        file_hash_sha256=digest,
        file_size_bytes=10,
        page_count=1,
        output_dir=str(output.relative_to(root)),
        extraction=ExtractionMetadata(model="test-model", status="processed", processed_at=now),
        security=security_from_level("D"),
    )


def _write_one_page_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Contenido importante.")
    doc.save(path)
    doc.close()


if __name__ == "__main__":
    unittest.main()

