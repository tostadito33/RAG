from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.indexing.embeddings.builder import EmbeddingIndexer
from src.indexing.embeddings.config import load_embedding_config
from src.indexing.embeddings.retriever import EmbeddingRetriever
from src.indexing.embeddings.storage import read_stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexacion vectorial OpenAI + Chroma para chunks RAG.")
    parser.add_argument("--log-level", default="INFO")
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_file = subparsers.add_parser("index-file")
    index_file.add_argument("--input", required=True)
    _add_common_index_args(index_file)

    index_dir = subparsers.add_parser("index-dir")
    index_dir.add_argument("--input", required=True)
    _add_common_index_args(index_dir)

    search = subparsers.add_parser("search")
    search.add_argument("--persist-dir", default=None)
    search.add_argument("--collection", default=None)
    search.add_argument("--query", required=True)
    search.add_argument("--top-k", type=int, default=10)
    search.add_argument("--embedding-model", default=None)
    search.add_argument("--embedding-dimensions", type=int, default=None)

    stats = subparsers.add_parser("stats")
    stats.add_argument("--persist-dir", default=None)
    stats.add_argument("--collection", default=None)

    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(levelname)s: %(message)s")

    if args.command == "index-file":
        config = _config_from_args(args)
        result = EmbeddingIndexer(config).build_from_file(Path(args.input), replace=args.replace)
        print(f"[DONE] Embeddings indexados: {result.num_chunks_indexed} chunks -> {result.persist_dir.resolve()} / {result.collection_name}")
    elif args.command == "index-dir":
        config = _config_from_args(args)
        result = EmbeddingIndexer(config).build_from_directory(Path(args.input), replace=args.replace)
        print(f"[DONE] Embeddings indexados: {result.num_chunks_indexed} chunks -> {result.persist_dir.resolve()} / {result.collection_name}")
    elif args.command == "search":
        config = load_embedding_config(
            model=args.embedding_model,
            dimensions=args.embedding_dimensions,
            persist_dir=args.persist_dir,
            collection_name=args.collection,
        )
        results = EmbeddingRetriever(config).search(args.query, top_k=args.top_k)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif args.command == "stats":
        config = load_embedding_config(persist_dir=args.persist_dir, collection_name=args.collection, require_api_key=False)
        print(json.dumps(read_stats(config.persist_dir), ensure_ascii=False, indent=2))


def _add_common_index_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--persist-dir", default=None)
    parser.add_argument("--collection", default=None)
    parser.add_argument("--embedding-model", default=None)
    parser.add_argument("--embedding-dimensions", type=int, default=None)
    parser.add_argument("--embedding-batch-size", type=int, default=None)
    parser.add_argument("--replace", action="store_true")


def _config_from_args(args: argparse.Namespace):
    return load_embedding_config(
        model=args.embedding_model,
        dimensions=args.embedding_dimensions,
        persist_dir=args.persist_dir,
        collection_name=args.collection,
        batch_size=args.embedding_batch_size,
    )


if __name__ == "__main__":
    main()
