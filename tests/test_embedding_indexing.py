from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.indexing.embeddings.builder import EmbeddingIndexer
from src.indexing.embeddings.chunk_loader import load_chunks_from_file
from src.indexing.embeddings.config import EmbeddingConfig
from src.indexing.embeddings.retriever import _format_results
from src.indexing.embeddings.storage import read_stats
from src.indexing.embeddings.utils import parse_json_field, to_chroma_metadata


class FakeEmbeddingClient:
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text) % 7), 1.0, 0.5] for text in texts]

    def embed_query(self, query: str) -> list[float]:
        return [1.0, 1.0, 0.5]


class EmbeddingIndexingTests(unittest.TestCase):
    def test_loader_uses_content_for_embedding_and_filters_invalid_chunks(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            chunks_path = Path(tmp) / "chunks.json"
            chunks_path.write_text(
                json.dumps(
                    {
                        "chunking_version": "1.0",
                        "chunks": [
                            _chunk("c1", content_for_embedding="Texto semantico enriquecido para embeddings"),
                            _chunk("c2", content_for_embedding="", content="Fallback de contenido original suficiente"),
                            _chunk("c3", content="", content_for_embedding=""),
                            {**_chunk("c4"), "should_index": False},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            config = EmbeddingConfig(openai_api_key="test", embedding_dimensions=3, persist_dir=Path(tmp))

            chunks, metadata, skips, total = load_chunks_from_file(chunks_path, config)

            self.assertEqual(total, 4)
            self.assertEqual(len(chunks), 2)
            self.assertEqual(chunks[0].embedding_text, "Texto semantico enriquecido para embeddings")
            self.assertIn("missing_content_for_embedding", chunks[1].quality_flags)
            self.assertEqual(skips["empty_embedding_text"], 1)
            self.assertEqual(skips["should_index_false"], 1)
            self.assertEqual(metadata["chunking_version"], "1.0")

    def test_metadata_serialization_for_chroma(self) -> None:
        payload = to_chroma_metadata({"pages": [1, 2], "section_path": ["A", "B"], "security_level_id": 3, "none": None})

        self.assertEqual(parse_json_field(payload["pages"], []), [1, 2])
        self.assertEqual(parse_json_field(payload["section_path"], []), ["A", "B"])
        self.assertEqual(payload["security_level_id"], 3)
        self.assertNotIn("none", payload)

    def test_build_index_writes_chroma_and_stats_without_openai(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            chunks_path = root / "chunks.json"
            chunks_path.write_text(json.dumps({"chunks": [_chunk("c1"), _chunk("c2", content="Contrato mantenimiento soporte remoto")]}), encoding="utf-8")
            config = EmbeddingConfig(
                openai_api_key="test",
                embedding_dimensions=3,
                persist_dir=root / "chroma",
                collection_name="test_collection",
                min_chars=5,
            )

            result = EmbeddingIndexer(config, embedding_client=FakeEmbeddingClient()).build_from_file(chunks_path, replace=True)
            stats = read_stats(config.persist_dir)

            self.assertEqual(result.num_chunks_indexed, 2)
            self.assertEqual(stats["num_chunks_indexed"], 2)
            self.assertTrue((config.persist_dir / "embedding_index_config.json").exists())
            self.assertTrue((config.persist_dir / "embedding_index_stats.json").exists())

    def test_retriever_result_format(self) -> None:
        chroma_result = {
            "ids": [["c1"]],
            "documents": [["Contenido original"]],
            "metadatas": [
                [
                    {
                        "document_id": "doc",
                        "source_file": "doc.pdf",
                        "pages": "[1]",
                        "section_path": '["Documento", "Seccion"]',
                        "security_level": "D",
                        "security_level_id": 3,
                        "chunking_version": "1.0",
                        "embedding_model": "text-embedding-3-large",
                        "embedding_dimensions": 3072,
                    }
                ]
            ],
            "distances": [[0.25]],
        }

        results = _format_results(chroma_result, top_k=5, filters={})

        self.assertEqual(results[0]["chunk_id"], "c1")
        self.assertEqual(results[0]["retriever"], "embedding")
        self.assertEqual(results[0]["rank"], 1)
        self.assertGreater(results[0]["score"], 0)
        self.assertEqual(results[0]["metadata"]["pages"], [1])
        self.assertEqual(results[0]["metadata"]["section_path"], ["Documento", "Seccion"])
        self.assertNotIn("content_type", results[0]["metadata"])


def _chunk(chunk_id: str, content: str = "Contenido original con soporte y mantenimiento", content_for_embedding: str | None = None) -> dict:
    return {
        "chunk_id": chunk_id,
        "document_id": "doc_test",
        "source_file": "documento.pdf",
        "pages": [1],
        "section_path": ["Documento", "Seccion"],
        "content": content,
        "content_for_embedding": content if content_for_embedding is None else content_for_embedding,
        "content_for_bm25": content,
        "security_level": "D",
        "security_level_id": 3,
        "token_count": 40,
        "char_count": len(content),
        "should_index": True,
    }


if __name__ == "__main__":
    unittest.main()
