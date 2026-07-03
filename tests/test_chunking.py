from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.chunking import chunk_all_documents, chunk_document_folder


class ChunkingTests(unittest.TestCase):
    def test_chunk_file_generates_chunks_and_updates_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = _write_document(Path(tmp) / "outputs" / "Contrato")
            original_clean = (folder / "document_limpio.md").read_text(encoding="utf-8")

            result = chunk_document_folder(folder)

            chunks_path = folder / "chunks.json"
            metadata = json.loads((folder / "document_metadata.json").read_text(encoding="utf-8"))
            chunks_payload = json.loads(chunks_path.read_text(encoding="utf-8"))
            self.assertFalse(result.skipped)
            self.assertTrue(chunks_path.exists())
            self.assertEqual((folder / "document_limpio.md").read_text(encoding="utf-8"), original_clean)
            self.assertEqual(metadata["chunking"]["status"], "processed")
            self.assertGreater(metadata["chunking"]["num_chunks"], 0)
            first = chunks_payload["chunks"][0]
            self.assertIn("content_for_embedding", first)
            self.assertIn("content_for_bm25", first)
            self.assertNotIn("keywords", first)
            self.assertNotIn("entities", first)
            self.assertNotIn("content_type", first)
            self.assertNotIn("Tipo de contenido:", first["content_for_embedding"])
            self.assertEqual(first["security_level"], "D")
            self.assertEqual(first["security_level_id"], 3)
            self.assertTrue(first["content"].strip())

    def test_chunk_file_skips_existing_chunks_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = _write_document(Path(tmp) / "outputs" / "Doc")
            chunk_document_folder(folder)

            result = chunk_document_folder(folder)

            self.assertTrue(result.skipped)

    def test_chunk_all_processes_multiple_folders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outputs = Path(tmp) / "outputs"
            _write_document(outputs / "Uno", document_id="doc_uno")
            _write_document(outputs / "Dos", document_id="doc_dos")

            results = chunk_all_documents(outputs)

            self.assertEqual(len(results), 2)
            self.assertTrue((outputs / "Uno" / "chunks.json").exists())
            self.assertTrue((outputs / "Dos" / "chunks.json").exists())

    def test_legal_clauses_faq_and_large_table_are_chunked_semantically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = _write_document(Path(tmp) / "outputs" / "Legal", body=_legal_body_with_table())

            chunk_document_folder(folder, force=True)

            payload = json.loads((folder / "chunks.json").read_text(encoding="utf-8"))
            chunks = payload["chunks"]
            self.assertTrue(all(chunk["content"].strip() for chunk in chunks))
            self.assertTrue(all(chunk["token_count"] <= 900 for chunk in chunks))
            self.assertTrue(any("Â¿QuÃ© cubre el servicio?" in chunk["content"] and "Cubre soporte" in chunk["content"] for chunk in chunks))

    def test_small_blocks_with_same_full_section_path_are_merged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            body = "\n".join(
                [
                    "# Manual",
                    "",
                    "## Requisitos",
                    "Primer bloque breve con información de acceso.",
                    "",
                    "Segundo bloque breve con herramientas necesarias.",
                ]
            )
            folder = _write_document(Path(tmp) / "outputs" / "Manual", body=body)

            chunk_document_folder(folder, force=True)

            chunks = json.loads((folder / "chunks.json").read_text(encoding="utf-8"))["chunks"]
            self.assertEqual(len(chunks), 1)
            self.assertEqual(chunks[0]["section_path"], ["Manual", "Requisitos"])
            self.assertIn("Primer bloque breve", chunks[0]["content"])
            self.assertIn("Segundo bloque breve", chunks[0]["content"])

def _write_document(folder: Path, document_id: str = "doc_test", body: str | None = None) -> Path:
    folder.mkdir(parents=True)
    clean = body or _default_body()
    (folder / "document_limpio.md").write_text(clean, encoding="utf-8")
    (folder / "document_metadata.json").write_text(
        json.dumps(
            {
                "document_id": document_id,
                "source_file": "documento.pdf",
                "file_hash_sha256": "abc123",
                "security": {"level": "D", "level_id": 3, "label": "restricted"},
                "extraction": {"model": "test-model", "status": "processed"},
                "cleaning": {"status": "processed"},
                "quality": {},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return folder


def _default_body() -> str:
    return "\n".join(
        [
            "---",
            "document_id: doc_test",
            "source_file: documento.pdf",
            "file_hash_sha256: abc123",
            "security_level: D",
            "---",
            "",
            "# Contrato de prueba",
            "",
            "<!-- page: 1 -->",
            "## CLÃUSULA PRIMERA Objeto",
            "CLIENTE recibe soporte tÃ©cnico. Contacto: info@example.com. CÃ³digo: ES_FL_007_19_V1.",
            "",
            "### 1.1.- Alcance",
            "El servicio incluye revisiones, versiones y soporte remoto durante 120 horas.",
        ]
    )


def _legal_body_with_table() -> str:
    rows = "\n".join(f"| {index} | Tarea {index} con contenido suficiente para retrieval hÃ­brido |" for index in range(1, 80))
    return "\n".join(
        [
            "---",
            "document_id: doc_test",
            "source_file: contrato.pdf",
            "file_hash_sha256: abc123",
            "security_level: D",
            "---",
            "",
            "# Contrato",
            "",
            "<!-- page: 1 -->",
            "### CLÃUSULA PRIMERA Objeto",
            "CLIENTE tiene derecho a recibir nuevas versiones y soporte.",
            "",
            "### 1.1.- Derechos del cliente",
            "El cliente puede solicitar asistencia en horario laboral y mantener acceso remoto seguro.",
            "",
            "## Â¿QuÃ© cubre el servicio?",
            "Cubre soporte, versiones, revisiones y resoluciÃ³n de incidencias.",
            "",
            "## Tabla de tareas",
            "| N | Tarea |",
            "| --- | --- |",
            rows,
        ]
    )
if __name__ == "__main__":
    unittest.main()

