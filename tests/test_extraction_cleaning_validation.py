from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.chunking.chunker import chunk_document_folder
from src.extraccion_limpieza.prompts import load_prompt, render_prompt


class ExtractionCleaningValidationTests(unittest.TestCase):
    def test_template_prompt_accepts_literal_json_braces(self) -> None:
        template = 'Example JSON: {"document_name": "$document_name", "items": []}'
        rendered = render_prompt(template, document_name="doc.pdf")
        self.assertIn('{"document_name": "doc.pdf", "items": []}', rendered)

    def test_template_prompt_missing_variable_has_clear_message(self) -> None:
        with self.assertRaisesRegex(ValueError, r"\$document_name"):
            render_prompt("Document: $document_name")

    def test_cleaning_prompt_loads_and_renders_with_json_payload(self) -> None:
        prompt = load_prompt(Path("prompts/document_structure_prompt.txt"))
        rendered = render_prompt(
            prompt,
            document_name="doc.pdf",
            document_type="technical",
            document_raw_markdown="# Documento\n\nURL: https://example.com",
        )
        self.assertIn("doc.pdf", rendered)
        self.assertIn("https://example.com", rendered)
        self.assertIn("document_limpio.md", rendered)

    def test_chunker_missing_clean_document_error_is_actionable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "outputs" / "Doc"
            folder.mkdir(parents=True)
            with self.assertRaisesRegex(FileNotFoundError, "Ejecuta primero"):
                chunk_document_folder(folder)


if __name__ == "__main__":
    unittest.main()
