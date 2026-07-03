from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.indexing.bm25.builder import BM25Indexer
from src.indexing.bm25.retriever import BM25Retriever


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexacion y busqueda BM25 sobre chunks RAG.")
    parser.add_argument("--log-level", default="INFO")
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_file = subparsers.add_parser("index-file", help="Indexa un unico chunks.json.")
    index_file.add_argument("--input", required=True)
    index_file.add_argument("--output", required=True)

    index_dir = subparsers.add_parser("index-dir", help="Indexa todos los chunks.json dentro de una carpeta.")
    index_dir.add_argument("--input", required=True)
    index_dir.add_argument("--output", required=True)

    search = subparsers.add_parser("search", help="Busca en un indice BM25 persistido.")
    search.add_argument("--index", required=True)
    search.add_argument("--query", required=True)
    search.add_argument("--top-k", type=int, default=10)

    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(levelname)s: %(message)s")

    if args.command == "index-file":
        result = BM25Indexer().build_from_file(Path(args.input), Path(args.output))
        print(f"[DONE] BM25 indexado: {result.num_chunks_indexed} chunks -> {Path(args.output).resolve()}")
    elif args.command == "index-dir":
        result = BM25Indexer().build_from_directory(Path(args.input), Path(args.output))
        print(f"[DONE] BM25 indexado: {result.num_chunks_indexed} chunks -> {Path(args.output).resolve()}")
    elif args.command == "search":
        results = BM25Retriever.load(Path(args.index)).search(args.query, top_k=args.top_k)
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
