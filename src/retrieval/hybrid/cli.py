from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.generation.ollama import OllamaRAGGenerator, load_ollama_generation_config
from src.generation.ollama.formatter import format_answer_json, format_answer_markdown, format_answer_sources_markdown
from src.retrieval.hybrid.chat_ui import run_chat_ui
from src.retrieval.hybrid.chat_ui_ngrok import run_chat_ui_with_ngrok
from src.retrieval.hybrid.diagnostics import evaluate_retrieval_modes, evaluate_results, load_eval_dataset
from src.retrieval.hybrid.filters import build_filters
from src.retrieval.hybrid.formatter import format_chunks, format_compare, format_json, format_pretty
from src.retrieval.hybrid.config import (
    BM25_TOP_K,
    EMBEDDING_TOP_K,
    FINAL_TOP_K,
    RERANK_CANDIDATE_K,
    RERANK_ENABLED,
    RERANK_TOP_K,
    RERANKER_BATCH_SIZE,
    RERANKER_DEVICE,
    RERANKER_MAX_LENGTH,
    RERANKER_MODEL,
    RERANKER_USE_FP16,
)
from src.retrieval.hybrid.retriever import HybridRetriever


def main() -> None:
    parser = argparse.ArgumentParser(description="Recuperacion hibrida BM25 + embeddings con RRF y reranking local BGE.")
    parser.add_argument("--log-level", default="INFO")
    subparsers = parser.add_subparsers(dest="command", required=True)
    search = subparsers.add_parser("search")
    _add_common_args(search)
    search.add_argument("--output-format", choices=["json", "pretty"], default="pretty")
    search.add_argument("--show-fusion-details", action="store_true")

    chat = subparsers.add_parser("chat")
    _add_retrieval_args(chat)
    chat.add_argument("--output-format", choices=["chunks", "json", "pretty"], default="chunks")
    chat.add_argument("--show-fusion-details", action="store_true")

    answer = subparsers.add_parser("answer", help="Recupera chunks y genera una respuesta argumentada con Ollama.")
    _add_common_args(answer)
    _add_ollama_args(answer)
    answer.add_argument("--output-format", choices=["markdown", "json"], default="markdown")

    answer_chat = subparsers.add_parser("answer-chat", help="Chat interactivo RAG con recuperacion hibrida + Ollama.")
    _add_retrieval_args(answer_chat)
    _add_ollama_args(answer_chat)
    answer_chat.add_argument("--output-format", choices=["markdown", "json"], default="markdown")

    chat_ui = subparsers.add_parser("chat-ui", help="Interfaz web local de chat RAG con recuperacion hibrida + Ollama.")
    _add_retrieval_args(chat_ui)
    _add_ollama_args(chat_ui)
    chat_ui.add_argument("--host", default="127.0.0.1", help="Host de la interfaz web local.")
    chat_ui.add_argument("--port", type=int, default=7860, help="Puerto de la interfaz web local.")
    chat_ui.add_argument("--open-browser", action="store_true", help="Abre la interfaz en el navegador predeterminado.")
    chat_ui.add_argument("--ngrok", action="store_true", help="Publica la interfaz con ngrok y muestra una URL externa HTTPS.")
    chat_ui.add_argument("--ngrok-bin", default="ngrok", help="Ruta o nombre del ejecutable de ngrok.")
    chat_ui.add_argument("--ngrok-api-url", default="http://127.0.0.1:4040", help="API local de ngrok usada para leer el tunel.")
    chat_ui.add_argument("--ngrok-region", default=None, help="Region opcional de ngrok, por ejemplo eu o us.")
    chat_ui.add_argument("--ngrok-domain", default=None, help="Dominio reservado opcional de ngrok.")
    chat_ui.add_argument("--ngrok-startup-timeout", type=float, default=30.0, help="Segundos maximos esperando la URL publica.")

    batch = subparsers.add_parser("batch")
    _add_retrieval_args(batch)
    batch.add_argument("--questions-file", required=True)
    batch.add_argument("--output", default=None)
    batch.add_argument("--output-format", choices=["json", "jsonl", "chunks", "pretty"], default="json")
    batch.add_argument("--show-fusion-details", action="store_true")
    batch.add_argument("--continue-on-error", action="store_true")

    compare = subparsers.add_parser("compare")
    _add_common_args(compare)
    compare.add_argument("--top-k", type=int, default=5)

    eval_parser = subparsers.add_parser("eval")
    _add_connection_args(eval_parser)
    _add_filter_args(eval_parser)
    eval_parser.add_argument("--bm25-top-k", type=int, default=BM25_TOP_K)
    eval_parser.add_argument("--embedding-top-k", type=int, default=EMBEDDING_TOP_K)
    eval_parser.add_argument("--final-top-k", type=int, default=FINAL_TOP_K)
    eval_parser.add_argument("--rrf-k", type=int, default=60)
    eval_parser.add_argument("--bm25-weight", type=float, default=1.0)
    eval_parser.add_argument("--embedding-weight", type=float, default=1.0)
    eval_parser.add_argument("--allow-partial", action="store_true")
    _add_rerank_args(eval_parser)
    eval_parser.add_argument("--dataset", required=True)

    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(levelname)s: %(message)s")

    if args.command == "search":
        retriever = _retriever(args)
        results = retriever.search(args.query, filters=_filters(args), max_security_level=args.max_security_level)
        if args.output_format == "json":
            print(format_json(results, show_fusion_details=args.show_fusion_details))
        else:
            print(format_pretty(results, show_fusion_details=args.show_fusion_details))
    elif args.command == "chat":
        retriever = _retriever(args)
        _run_chat(retriever, args)
    elif args.command == "answer":
        retriever = _retriever(args)
        _run_answer(retriever, args)
    elif args.command == "answer-chat":
        retriever = _retriever(args)
        _run_answer_chat(retriever, args)
    elif args.command == "chat-ui":
        retriever = _retriever(args)
        generator = _generator(args)
        if args.ngrok:
            run_chat_ui_with_ngrok(
                retriever,
                generator,
                host=args.host,
                port=args.port,
                filters=_filters(args),
                max_security_level=args.max_security_level,
                open_browser=args.open_browser,
                ngrok_bin=args.ngrok_bin,
                ngrok_api_url=args.ngrok_api_url,
                ngrok_region=args.ngrok_region,
                ngrok_domain=args.ngrok_domain,
                ngrok_startup_timeout=args.ngrok_startup_timeout,
            )
        else:
            run_chat_ui(
                retriever,
                generator,
                host=args.host,
                port=args.port,
                filters=_filters(args),
                max_security_level=args.max_security_level,
                open_browser=args.open_browser,
            )
    elif args.command == "batch":
        retriever = _retriever(args)
        output = _run_batch(retriever, args)
        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
        else:
            print(output)
    elif args.command == "compare":
        rerank_enabled = args.rerank_enabled is not False
        retriever = _retriever(args, final_top_k=args.top_k, rerank_enabled=rerank_enabled)
        bm25, embedding, hybrid = retriever.raw_results(
            args.query,
            filters=_filters(args),
            max_security_level=args.max_security_level,
            rrf_top_k=args.rerank_candidate_k,
        )
        reranked = []
        if rerank_enabled and retriever.reranker is not None:
            reranked = retriever.reranker.rerank(args.query, hybrid, args.rerank_top_k)
        print(format_compare(f"BM25 TOP {args.top_k}", bm25[: args.top_k]))
        print()
        print(format_compare(f"EMBEDDINGS TOP {args.top_k}", embedding[: args.top_k]))
        print()
        print(format_compare(f"HYBRID RRF SIN RERANK TOP {args.top_k}", hybrid[: args.top_k]))
        if reranked:
            print()
            print(format_compare(f"HYBRID RRF + RERANK TOP {args.rerank_top_k}", reranked))
    elif args.command == "eval":
        retriever = _retriever(args)
        dataset = load_eval_dataset(Path(args.dataset))
        if args.rerank_enabled is False:
            metrics = evaluate_results(dataset, lambda query: retriever.search(query, filters=_filters(args)), args.final_top_k)
        else:
            metrics = evaluate_retrieval_modes(
                dataset,
                retriever,
                filters=_filters(args),
                max_security_level=args.max_security_level,
                top_k=args.rerank_top_k,
            )
        print(json.dumps(metrics, ensure_ascii=False, indent=2))


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--query", required=True)
    _add_retrieval_args(parser)


def _add_retrieval_args(parser: argparse.ArgumentParser) -> None:
    _add_connection_args(parser)
    parser.add_argument("--bm25-top-k", type=int, default=BM25_TOP_K)
    parser.add_argument("--embedding-top-k", type=int, default=EMBEDDING_TOP_K)
    parser.add_argument("--final-top-k", type=int, default=FINAL_TOP_K)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--bm25-weight", type=float, default=1.0)
    parser.add_argument("--embedding-weight", type=float, default=1.0)
    _add_filter_args(parser)
    parser.add_argument("--allow-partial", action="store_true")
    _add_rerank_args(parser)


def _add_rerank_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--rerank-enabled", dest="rerank_enabled", action="store_true", default=None)
    parser.add_argument("--no-rerank", dest="rerank_enabled", action="store_false")
    parser.add_argument("--rerank-candidate-k", type=int, default=RERANK_CANDIDATE_K)
    parser.add_argument("--rerank-top-k", type=int, default=RERANK_TOP_K)
    parser.add_argument("--reranker-model", default=RERANKER_MODEL)
    parser.add_argument("--reranker-max-length", type=int, default=RERANKER_MAX_LENGTH)
    parser.add_argument("--reranker-batch-size", type=int, default=RERANKER_BATCH_SIZE)
    parser.add_argument("--reranker-device", default=RERANKER_DEVICE, help="auto, cpu, cuda, cuda:0, etc.")
    parser.add_argument("--no-reranker-fp16", dest="reranker_use_fp16", action="store_false", default=RERANKER_USE_FP16)


def _add_ollama_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--ollama-model", default=None, help="Modelo local de Ollama. Por defecto OLLAMA_MODEL.")
    parser.add_argument("--ollama-base-url", default=None, help="URL base de Ollama. Por defecto OLLAMA_BASE_URL.")
    parser.add_argument("--ollama-temperature", type=float, default=None)
    parser.add_argument("--ollama-num-ctx", type=int, default=None)
    parser.add_argument("--ollama-num-predict", type=int, default=None)
    parser.add_argument("--ollama-timeout", type=int, default=None)
    parser.add_argument("--rag-max-context-chars", type=int, default=None)
    parser.add_argument("--rag-max-chunk-chars", type=int, default=None)


def _add_connection_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--bm25-index", default="data/indexes/bm25")
    parser.add_argument("--chroma-persist-dir", default="data/indexes/chroma")
    parser.add_argument("--chroma-collection", default="rag_chunks_openai")


def _add_filter_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--source-file", default=None)
    parser.add_argument("--document-id", default=None)
    parser.add_argument("--max-security-level", type=int, default=None)
    parser.add_argument("--chunking-version", default=None)


def _retriever(args: argparse.Namespace, **overrides) -> HybridRetriever:
    return HybridRetriever(
        bm25_index_path=args.bm25_index,
        chroma_persist_dir=args.chroma_persist_dir,
        chroma_collection=args.chroma_collection,
        bm25_top_k=overrides.get("bm25_top_k", args.bm25_top_k),
        embedding_top_k=overrides.get("embedding_top_k", args.embedding_top_k),
        final_top_k=overrides.get("final_top_k", args.final_top_k),
        rrf_k=args.rrf_k,
        bm25_weight=args.bm25_weight,
        embedding_weight=args.embedding_weight,
        allow_partial=args.allow_partial,
        rerank_enabled=overrides.get("rerank_enabled", RERANK_ENABLED if args.rerank_enabled is None else args.rerank_enabled),
        reranker_model=overrides.get("reranker_model", args.reranker_model),
        rerank_candidate_k=overrides.get("rerank_candidate_k", args.rerank_candidate_k),
        rerank_top_k=overrides.get("rerank_top_k", args.rerank_top_k),
        reranker_max_length=overrides.get("reranker_max_length", args.reranker_max_length),
        reranker_batch_size=overrides.get("reranker_batch_size", args.reranker_batch_size),
        reranker_use_fp16=overrides.get("reranker_use_fp16", args.reranker_use_fp16),
        reranker_device=overrides.get("reranker_device", args.reranker_device),
    )


def _filters(args: argparse.Namespace) -> dict:
    return build_filters(
        document_id=args.document_id,
        source_file=args.source_file,
        chunking_version=args.chunking_version,
    )


def _run_chat(retriever: HybridRetriever, args: argparse.Namespace) -> None:
    print("Modo chat de recuperacion. Escribe una pregunta y pulsa Enter. Usa 'salir', 'exit' o Ctrl+C para terminar.")
    while True:
        try:
            query = input("\nPregunta> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not query:
            continue
        if query.lower() in {"salir", "exit", "quit", "q"}:
            break
        try:
            results = retriever.search(query, filters=_filters(args), max_security_level=args.max_security_level)
        except Exception as exc:
            print(f"ERROR: {exc}")
            continue
        if args.output_format == "json":
            print(format_json(results, show_fusion_details=args.show_fusion_details))
        elif args.output_format == "pretty":
            print(format_pretty(results, show_fusion_details=args.show_fusion_details))
        else:
            print(format_chunks(results, show_fusion_details=args.show_fusion_details))


def _run_answer(retriever: HybridRetriever, args: argparse.Namespace) -> None:
    results = retriever.search(args.query, filters=_filters(args), max_security_level=args.max_security_level)
    generator = _generator(args)
    if args.output_format == "json":
        answer = generator.answer(args.query, results)
        print(format_answer_json(answer))
        return
    _print_streaming_answer(generator, args.query, results)


def _run_answer_chat(retriever: HybridRetriever, args: argparse.Namespace) -> None:
    generator = _generator(args)
    print("Modo chat RAG con Ollama. Escribe una pregunta y pulsa Enter. Usa 'salir', 'exit' o Ctrl+C para terminar.")
    while True:
        try:
            query = input("\nPregunta> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not query:
            continue
        if query.lower() in {"salir", "exit", "quit", "q"}:
            break
        try:
            results = retriever.search(query, filters=_filters(args), max_security_level=args.max_security_level)
            if args.output_format == "json":
                answer = generator.answer(query, results)
                print(format_answer_json(answer))
            else:
                _print_streaming_answer(generator, query, results)
        except Exception as exc:
            print(f"ERROR: {exc}")
            continue


def _print_streaming_answer(generator: OllamaRAGGenerator, query: str, results: list[dict]) -> None:
    streamed = False

    def write_token(token: str) -> None:
        nonlocal streamed
        streamed = True
        print(token, end="", flush=True)

    answer = generator.answer(query, results, on_token=write_token)
    if not streamed:
        print(format_answer_markdown(answer))
        return
    sources = format_answer_sources_markdown(answer)
    if sources:
        print(f"\n\n{sources}")
    else:
        print()


def _generator(args: argparse.Namespace) -> OllamaRAGGenerator:
    config = load_ollama_generation_config(
        model=args.ollama_model,
        base_url=args.ollama_base_url,
        temperature=args.ollama_temperature,
        num_ctx=args.ollama_num_ctx,
        num_predict=args.ollama_num_predict,
        timeout_seconds=args.ollama_timeout,
        max_context_chars=args.rag_max_context_chars,
        max_chunk_chars=args.rag_max_chunk_chars,
    )
    return OllamaRAGGenerator(config)


def _run_batch(retriever: HybridRetriever, args: argparse.Namespace) -> str:
    questions = _load_questions_file(Path(args.questions_file))
    if not questions:
        raise ValueError("El archivo de preguntas no contiene ninguna pregunta valida.")
    rows = []
    for item in questions:
        try:
            results = retriever.search(item["query"], filters=_filters(args), max_security_level=args.max_security_level)
        except Exception as exc:
            if not args.continue_on_error:
                raise
            rows.append({"id": item.get("id"), "query": item["query"], "error": str(exc), "chunks": []})
            continue
        rows.append({"id": item.get("id"), "query": item["query"], "chunks": results})
    if args.output_format == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    if args.output_format == "jsonl":
        return "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)
    return _format_batch_text(rows, pretty=args.output_format == "pretty", show_fusion_details=args.show_fusion_details)


def _load_questions_file(path: Path) -> list[dict[str, str | None]]:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, list):
            raise ValueError("El JSON de preguntas debe ser una lista.")
        questions = []
        for index, item in enumerate(data, start=1):
            question = _question_item(item, index)
            if question["query"]:
                questions.append(question)
        return questions
    questions = []
    for index, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        query = line.strip()
        if not query or query.startswith("#"):
            continue
        questions.append({"id": str(index), "query": query})
    return questions


def _question_item(item: object, index: int) -> dict[str, str | None]:
    if isinstance(item, str):
        return {"id": str(index), "query": item.strip()}
    if isinstance(item, dict):
        query = str(item.get("query") or item.get("question") or "").strip()
        item_id = item.get("id")
        return {"id": str(item_id) if item_id is not None else str(index), "query": query}
    raise ValueError("Cada pregunta debe ser un string o un objeto con campo 'query'.")


def _format_batch_text(rows: list[dict[str, object]], *, pretty: bool, show_fusion_details: bool) -> str:
    blocks = []
    for index, row in enumerate(rows, start=1):
        header = f"Pregunta {row.get('id') or index}: {row.get('query')}"
        if row.get("error"):
            blocks.append(f"{header}\nERROR: {row.get('error')}")
            continue
        chunks = row.get("chunks")
        if not isinstance(chunks, list):
            chunks = []
        body = format_pretty(chunks, show_fusion_details=show_fusion_details) if pretty else format_chunks(chunks, show_fusion_details=show_fusion_details)
        blocks.append(f"{header}\n\n{body}")
    return "\n\n".join(blocks)


if __name__ == "__main__":
    main()


