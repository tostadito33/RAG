from __future__ import annotations

import unittest

from src.extraccion_limpieza.cleaner import clean_markdown_for_indexing


class CleanerTests(unittest.TestCase):
    def test_clean_markdown_for_indexing_preserves_critical_content(self) -> None:
        raw = "\n".join(
            [
                "<!-- document_id: doc_test -->",
                "<!-- source_file: documento.pdf -->",
                "",
                "# Documento de prueba",
                "",
                "<!-- page: 1 -->",
                "<!-- source_page: 1 | block_id: b1 | confidence: high -->",
                "<!-- visual_element: logo | relevance: low | description: Logo de marca. -->",
                "Logo de marca.",
                "1",
                "MARCA 1",
                "",
                "## Ventajas",
                "## Carga de datos instantanea",
                "Contacto: info@example.com",
                "Web: https://example.com",
                "Fecha: 10/06/2026",
                "Ahorro del 75%",
                "Codigo: ES_FL_007_19_V1",
                "",
                "| N | Valor |",
                "|---|---|",
                "| 1 | 100% |",
            ]
        )
        limpio, report = clean_markdown_for_indexing(
            raw,
            {
                "document_id": "doc_test",
                "source_file": "documento.pdf",
                "file_hash_sha256": "abc123",
                "security_level": "D",
                "extraction_model": "test-model",
            },
            {
                "repeated_footers": ["MARCA {page}"],
                "sections": [
                    {
                        "title": "Ventajas",
                        "children": [{"title": "Carga de datos instantanea", "level": 3}],
                    }
                ],
            },
        )

        self.assertTrue(limpio.startswith("# Documento de prueba"))
        self.assertNotIn("document_id: doc_test", limpio.split("\n\n", 1)[0])
        self.assertIn("<!-- page: 1 -->", limpio)
        self.assertNotIn("source_page", limpio)
        self.assertNotIn("Logo de marca.", limpio)
        self.assertNotIn("\n1\n", limpio)
        self.assertNotIn("MARCA 1", limpio)
        self.assertIn("### Carga de datos instantanea", limpio)
        for token in ["info@example.com", "https://example.com", "10/06/2026", "75%", "ES_FL_007_19_V1"]:
            self.assertIn(token, limpio)
        self.assertIn("| N | Valor |", limpio)
        self.assertEqual(sum(1 for line in limpio.splitlines() if line.startswith("# ")), 1)
        self.assertEqual(report.missing_critical_tokens, [])

    def test_heading_hierarchy_for_legal_and_form_patterns(self) -> None:
        raw = "\n".join(
            [
                "# Documento",
                "### 1.- MODELO DE DENUNCIA",
                "## 1.2.-Por correo electronico",
                "#### ANEXO I Datos",
                "#### CLÃUSULA PRIMERA Objeto",
                "## II. Datos de la persona solicitante",
                "### Solicitud",
            ]
        )
        limpio, report = clean_markdown_for_indexing(raw, {"document_id": "doc_test", "source_file": "documento.pdf"})

        self.assertIn("### 1.- MODELO DE DENUNCIA", limpio)
        self.assertIn("## 1.2.- Por correo electronico", limpio)
        self.assertIn("## ANEXO I Datos", limpio)
        self.assertIn("## CLÃUSULA PRIMERA Objeto", limpio)
        self.assertIn("## II. Datos de la persona solicitante", limpio)
        self.assertIn("### Solicitud", limpio)
        self.assertGreaterEqual(len(report.heading_adjustments), 2)

    def test_responsibility_table_becomes_semantic_sections(self) -> None:
        raw = "\n".join(
            [
                "# Documento",
                "| NÂº | Responsabilidad | Cod. | Tareas | Conocimientos EspecÃ­ficos |",
                "| --- | --- | --- | --- | --- |",
                "| 1 | Agilidad | 1.1 | Resolver incidencias | Scrum y Kanban |",
                "| 1 | Agilidad | 1.2 | Coordinar entregas | Scrum y Kanban |",
            ]
        )
        limpio, report = clean_markdown_for_indexing(raw, {"document_id": "doc_test", "source_file": "documento.pdf"})

        self.assertIn("## Responsabilidades del puesto", limpio)
        self.assertIn("### 1 Agilidad", limpio)
        self.assertIn("**Conocimientos especÃ­ficos:** Scrum y Kanban", limpio)
        self.assertIn("- **1.1** Resolver incidencias", limpio)
        self.assertEqual(report.tables_converted_to_semantic_sections, 1)

    def test_broken_table_does_not_leave_separator_row(self) -> None:
        raw = "\n".join(["# Documento", "| --- | --- |", "| Nombre | Duarte |", "| Email | duarte@example.com |"])
        limpio, report = clean_markdown_for_indexing(raw, {"document_id": "doc_test", "source_file": "documento.pdf"})

        self.assertNotIn("| --- | --- |", limpio)
        self.assertIn("- Nombre: Duarte", limpio)
        self.assertIn("duarte@example.com", limpio)
        self.assertEqual(report.broken_tables_repaired, 1)
        self.assertEqual(report.missing_critical_tokens, [])

    def test_definition_table_becomes_semantic_sections(self) -> None:
        raw = "\n".join(
            [
                "# Documento",
                "| Competencia | DefiniciÃ³n | Seleccionada |",
                "| --- | --- | --- |",
                "| Feedback | Comunicar mejoras de forma clara | X |",
            ]
        )
        limpio, report = clean_markdown_for_indexing(raw, {"document_id": "doc_test", "source_file": "documento.pdf"})

        self.assertIn("### Feedback", limpio)
        self.assertIn("**DefiniciÃ³n:** Comunicar mejoras de forma clara", limpio)
        self.assertIn("**Seleccionada:** Sí", limpio)
        self.assertEqual(report.tables_converted_to_semantic_sections, 1)


if __name__ == "__main__":
    unittest.main()

