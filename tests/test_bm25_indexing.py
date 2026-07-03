from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.indexing.bm25.builder import BM25Indexer, load_chunks_file
from src.indexing.bm25.retriever import BM25Retriever
from src.indexing.bm25.tokenizer import SpanishBM25Tokenizer


class BM25IndexingTests(unittest.TestCase):
    def test_tokenizer_preserves_business_terms_and_codes(self) -> None:
        tokens = SpanishBM25Tokenizer().tokenize("RGPD ERP CRM SGA BPM NIF ES_FL_007_19_V1 protección de datos")

        for token in ["rgpd", "erp", "crm", "sga", "bpm", "nif", "es_fl_007_19_v1", "proteccion", "datos"]:
            self.assertIn(token, tokens)

    def test_load_chunks_file_supports_root_chunks_and_filters_non_dicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chunks.json"
            path.write_text(json.dumps({"chunking_version": "1.0", "chunks": [_chunk("c1"), "bad"]}), encoding="utf-8")

            chunks, metadata = load_chunks_file(path)

            self.assertEqual(len(chunks), 1)
            self.assertEqual(metadata["chunking_version"], "1.0")

    def test_build_search_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chunks_path = root / "chunks.json"
            output_dir = root / "bm25"
            chunks_path.write_text(
                json.dumps(
                    {
                        "document_id": "doc_test",
                        "source_file": "contrato.pdf",
                        "chunking_version": "1.0",
                        "chunks": [
                            _chunk("c1", "El mantenimiento incluye soporte remoto y nuevas versiones."),
                            _chunk("c2", "La formación cubre instalación y primeros pasos."),
                            _chunk("c3", ""),
                            {**_chunk("c4", "No indexar este chunk."), "should_index": False},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = BM25Indexer().build_from_file(chunks_path, output_dir)
            retriever = BM25Retriever.load(output_dir)
            results = retriever.search("que incluye el mantenimiento", top_k=5)

            self.assertEqual(result.num_chunks_total, 4)
            self.assertEqual(result.num_chunks_indexed, 2)
            self.assertTrue((output_dir / "bm25_index.pkl").exists())
            self.assertTrue((output_dir / "bm25_chunks.json").exists())
            self.assertTrue((output_dir / "bm25_config.json").exists())
            self.assertTrue((output_dir / "bm25_stats.json").exists())
            self.assertGreaterEqual(len(results), 1)
            self.assertEqual(results[0]["retriever"], "bm25")
            self.assertIn("score", results[0])
            self.assertIn("metadata", results[0])
            self.assertNotIn("content_type", results[0]["metadata"])

    def test_build_from_directory_indexes_nested_chunks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "one"
            second = root / "two"
            first.mkdir()
            second.mkdir()
            (first / "chunks.json").write_text(
                json.dumps({"chunks": [_chunk("c1", "RGPD y seguridad para proteccion de datos empresariales")]}),
                encoding="utf-8",
            )
            (second / "chunks.json").write_text(
                json.dumps([_chunk("c2", "ERP y CRM para gestion comercial y operativa")]),
                encoding="utf-8",
            )

            result = BM25Indexer().build_from_directory(root, root / "index")

            self.assertEqual(result.num_chunks_indexed, 2)


def _chunk(chunk_id: str, text: str = "Contenido de mantenimiento ERP.") -> dict:
    return {
        "chunk_id": chunk_id,
        "document_id": "doc_test",
        "source_file": "documento.pdf",
        "pages": [1],
        "section_path": ["Documento", "Sección"],
        "content": text,
        "content_for_bm25": text,
        "security_level": "D",
        "security_level_id": 3,
        "token_count": 50,
        "char_count": len(text),
        "should_index": True,
    }


if __name__ == "__main__":
    unittest.main()
