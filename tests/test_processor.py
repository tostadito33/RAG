from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import fitz

from src.config import Settings
from src.extraccion_limpieza.cleaning_report import CleaningReport
from src.extraccion_limpieza.processor import DocumentProcessor
from src.extraccion_limpieza.schemas import PageExtraction


class ProcessorTests(unittest.TestCase):
    def test_process_file_generates_only_three_document_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf_path = root / "PDFs" / "doc.pdf"
            pdf_path.parent.mkdir()
            _write_pdf(pdf_path)
            settings = _settings(root)
            processor = DocumentProcessor(settings)
            processor._extract_page = lambda *_args, **_kwargs: PageExtraction(
                document_name="doc.pdf",
                page_number=1,
                total_pages=1,
                page_type="content",
                language="es",
                title_candidates=["Documento"],
                page_markdown=(
                    "# Documento\n\n"
                    "<!-- source_page: 1 | block_id: b1 | confidence: high -->\n"
                    "Email: info@example.com\n"
                    "Web: https://example.com\n"
                    "Fecha: 10/06/2026\n"
                    "Ahorro: 75%\n"
                    "Codigo: ES_FL_007_19_V1\n\n"
                    "| N | Tarea |\n| --- | --- |\n| 1 | Revisar |\n"
                ),
            )
            processor._clean_document = lambda raw, metadata, pages: (_canonical_clean(), CleaningReport(cleaning_version="2.0"))

            output_dir = processor.process_file(pdf_path, security_level="D")

            names = {path.name for path in output_dir.iterdir()}
            self.assertEqual(names, {"document_raw.md", "document_limpio.md", "document_metadata.json"})
            limpio = (output_dir / "document_limpio.md").read_text(encoding="utf-8")
            metadata = json.loads((output_dir / "document_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(sum(1 for line in limpio.splitlines() if line.startswith("# ")), 1)
            for token in ["info@example.com", "https://example.com", "10/06/2026", "75%", "ES_FL_007_19_V1"]:
                self.assertIn(token, limpio)
            self.assertIn("## Contacto y referencias", limpio)
            self.assertNotIn("## Resumen completo del documento", limpio)
            self.assertNotIn("## Información clave", limpio)
            self.assertNotIn("<!-- page:", limpio)
            self.assertEqual(metadata["security"]["level"], "D")
            self.assertEqual(metadata["extraction"]["status"], "processed")
            self.assertEqual(metadata["extraction"]["successful_pages"], 1)
            self.assertEqual(metadata["quality"]["missing_critical_tokens"], [])

    def test_duplicate_skips_without_extracting_and_force_reprocesses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf_path = root / "PDFs" / "doc.pdf"
            pdf_path.parent.mkdir()
            _write_pdf(pdf_path)
            settings = _settings(root)
            processor = DocumentProcessor(settings)
            calls = {"count": 0}

            def fake_extract(*_args, **_kwargs):
                calls["count"] += 1
                return PageExtraction(
                    document_name="doc.pdf",
                    page_number=1,
                    total_pages=1,
                    page_type="content",
                    page_markdown="# Documento\n\nContenido.",
                )

            processor._extract_page = fake_extract
            processor._clean_document = lambda raw, metadata, pages: (_canonical_clean(), CleaningReport(cleaning_version="2.0"))
            processor.process_file(pdf_path)
            processor.process_file(pdf_path)
            processor.process_file(pdf_path, force=True)

            self.assertEqual(calls["count"], 2)

    def test_all_pages_fail_cancels_without_clean_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf_path = root / "PDFs" / "doc.pdf"
            pdf_path.parent.mkdir()
            _write_pdf(pdf_path)
            settings = _settings(root)
            processor = DocumentProcessor(settings)
            processor._extract_page = lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("boom"))

            with self.assertRaisesRegex(RuntimeError, "Todas las paginas fallaron"):
                processor.process_file(pdf_path, force=True)

            self.assertFalse((root / "outputs" / "doc" / "document_limpio.md").exists())

    def test_large_raw_document_is_cleaned_in_batches_without_final_assembly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompts_dir = root / "prompts"
            prompts_dir.mkdir()
            (prompts_dir / "document_structure_prompt.txt").write_text(
                "Documento: $document_name\nTipo: $document_type\nRaw:\n$document_raw_markdown",
                encoding="utf-8",
            )
            settings = _settings(root)
            settings = Settings(
                **{
                    **settings.__dict__,
                    "cleaning_single_pass_max_chars": 200,
                    "cleaning_batch_max_chars": 180,
                }
            )
            processor = DocumentProcessor(settings)
            fake_openai = _FakeOpenAI()
            processor._openai = fake_openai
            pages = [
                PageExtraction(
                    document_name="doc.pdf",
                    page_number=index,
                    total_pages=4,
                    page_type="content",
                    page_markdown=f"## Seccion {index}\n\nContenido util pagina {index}. " + ("x" * 6_000),
                )
                for index in range(1, 5)
            ]
            raw = "\n".join(
                [
                    "# Documento",
                    "",
                    *[
                        f"---\n\n<!-- page: {page.page_number} -->\n<!-- page_type: content -->\n\n{page.page_markdown}\n"
                        for page in pages
                    ],
                ]
            )

            clean, report = processor._clean_document(raw, {"source_file": "doc.pdf", "document_id": "doc_test"}, pages)

            self.assertEqual(report.cleaning_version, "2.0")
            self.assertGreaterEqual(len(fake_openai.prompts), 2)
            self.assertIn("cleaning_batch: 1/", fake_openai.prompts[0])
            self.assertFalse(any("Batches limpios:" in prompt for prompt in fake_openai.prompts))
            self.assertIn("# Documento limpio", clean)
            self.assertIn("## Batch limpio", clean)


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


def _write_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Contenido.")
    doc.save(path)
    doc.close()


def _canonical_clean() -> str:
    return "\n".join(
        [
            "# Documento",
            "",
            "## Contacto y referencias",
            "",
            "- Email: info@example.com",
            "- Web: https://example.com",
            "- Fecha: 10/06/2026",
            "- Ahorro: 75%",
            "- Codigo: ES_FL_007_19_V1",
            "",
            "## Contenido principal",
            "",
            "Contenido limpio y organizado.",
            "",
        ]
    )


class _FakeOpenAI:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def canonicalize_document(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return "# Documento limpio\n\n## Batch limpio\n\nTexto util limpio.\n"


if __name__ == "__main__":
    unittest.main()

