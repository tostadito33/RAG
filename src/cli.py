from __future__ import annotations

import argparse
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

from src.chunking import chunk_all_documents, chunk_document_folder
from src.config import load_settings
from src.extraccion_limpieza.processor import DocumentProcessor
from src.indexing.bm25 import BM25Indexer
from src.indexing.embeddings import EmbeddingIndexer
from src.indexing.embeddings.config import load_embedding_config

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline documental simplificado para RAG empresarial.")
    parser.add_argument("--model", help="Sobrescribe OPENAI_EXTRACTION_MODEL para esta ejecucion.")
    parser.add_argument("--log-level", default="INFO", help="Nivel de log: DEBUG, INFO, WARNING, ERROR.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    process_file = subparsers.add_parser("process-file", help="Procesa un PDF y genera raw, limpio y metadata.")
    process_file.add_argument("pdf_path")
    process_file.add_argument("--force", action="store_true")
    process_file.add_argument("--security-level", default=None, help="A, B, C, D o alias: public/internal/confidential/restricted.")

    process_all = subparsers.add_parser("process-all", help="Procesa todos los PDFs de la carpeta de entrada.")
    process_all.add_argument("--force", action="store_true")
    process_all.add_argument("--security-level", default=None, help="A, B, C, D o alias: public/internal/confidential/restricted.")

    chunk_file = subparsers.add_parser("chunk-file", help="Genera chunks.json para un documento ya procesado.")
    chunk_file.add_argument("output_dir")
    chunk_file.add_argument("--force", action="store_true")

    chunk_all = subparsers.add_parser("chunk-all", help="Genera chunks.json para todos los documentos procesados.")
    chunk_all.add_argument("--force", action="store_true")

    pipeline = subparsers.add_parser("pipeline", help="Ejecuta process-all + chunk-all + BM25 opcional.")
    pipeline.add_argument("--force", action="store_true")
    pipeline.add_argument("--security-level", default=None, help="A, B, C, D o alias: public/internal/confidential/restricted.")
    pipeline.add_argument("--build-bm25", action="store_true", help="Construye indice BM25 al final del pipeline.")
    pipeline.add_argument("--skip-bm25", action="store_true", help="No construye indice BM25.")
    pipeline.add_argument("--bm25-output", default="data/indexes/bm25", help="Carpeta de salida del indice BM25.")
    pipeline.add_argument("--build-embeddings", action="store_true", help="Construye indice vectorial OpenAI + Chroma al final del pipeline.")
    pipeline.add_argument("--skip-embeddings", action="store_true", help="No construye indice vectorial.")
    pipeline.add_argument("--embedding-model", default=None, help="Modelo de embeddings OpenAI.")
    pipeline.add_argument("--embedding-dimensions", type=int, default=None, help="Dimensiones de embeddings.")
    pipeline.add_argument("--chroma-persist-dir", default=None, help="Carpeta persistente Chroma.")
    pipeline.add_argument("--chroma-collection", default=None, help="Nombre de coleccion Chroma.")
    pipeline.add_argument("--embedding-batch-size", type=int, default=None, help="Tamano de batch para embeddings.")

    args = parser.parse_args()
    _configure_logging(args.log_level)
    settings = load_settings(model_override=args.model, require_api_key=args.command not in {"chunk-file", "chunk-all"})
    processor = DocumentProcessor(settings)

    if args.command == "process-file":
        processor.process_file(Path(args.pdf_path), force=args.force, security_level=args.security_level)
    elif args.command == "process-all":
        outputs = processor.process_all(force=args.force, security_level=args.security_level)
        console.print(f"[green][DONE][/] Documentos procesados: {len(outputs)}")
    elif args.command == "chunk-file":
        result = chunk_document_folder(Path(args.output_dir), force=args.force)
        if result.skipped:
            console.print(f"[yellow][SKIP][/] chunks.json ya existe: {result.chunks_file}")
        else:
            console.print(f"[green][DONE][/] Chunks generados: {result.num_chunks} -> {result.chunks_file}")
    elif args.command == "chunk-all":
        results = chunk_all_documents(settings.output_dir, force=args.force)
        generated = sum(1 for result in results if not result.skipped)
        skipped = sum(1 for result in results if result.skipped)
        console.print(f"[green][DONE][/] Documentos chunked: {generated}. Saltados: {skipped}.")
    elif args.command == "pipeline":
        outputs = processor.process_all(force=args.force, security_level=args.security_level)
        results = chunk_all_documents(settings.output_dir, force=args.force)
        generated = sum(1 for result in results if not result.skipped)
        skipped = sum(1 for result in results if result.skipped)
        bm25_message = "BM25 omitido"
        if not args.skip_bm25:
            bm25_result = BM25Indexer().build_from_directory(settings.output_dir, Path(args.bm25_output))
            bm25_message = f"BM25 indexado: {bm25_result.num_chunks_indexed} chunks -> {Path(args.bm25_output).resolve()}"
        embeddings_message = "Embeddings omitidos"
        if args.build_embeddings and not args.skip_embeddings:
            embedding_config = load_embedding_config(
                model=args.embedding_model,
                dimensions=args.embedding_dimensions,
                persist_dir=args.chroma_persist_dir,
                collection_name=args.chroma_collection,
                batch_size=args.embedding_batch_size,
            )
            embedding_result = EmbeddingIndexer(embedding_config).build_from_directory(settings.output_dir)
            embeddings_message = f"Embeddings indexados: {embedding_result.num_chunks_indexed} chunks -> {embedding_result.persist_dir.resolve()}"
        console.print(
            f"[green][DONE][/] Procesados: {len(outputs)}. Chunks generados: {generated}. Saltados: {skipped}. {bm25_message}. {embeddings_message}."
        )


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True)],
    )


if __name__ == "__main__":
    main()

