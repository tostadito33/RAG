from __future__ import annotations

import json
import logging
import threading
import webbrowser
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from src.generation.openai.generator import OpenAIRAGGenerator
from src.retrieval.hybrid.retriever import HybridRetriever

logger = logging.getLogger(__name__)
ASSET_DIR = Path(__file__).with_name("chat_ui_assets")
INDEX_HTML = (ASSET_DIR / "index.html").read_text(encoding="utf-8")


class ChatUIApp:
    def __init__(
        self,
        retriever: HybridRetriever,
        generator: OpenAIRAGGenerator,
        *,
        filters: dict[str, Any] | None = None,
        max_security_level: int | None = None,
    ) -> None:
        self.retriever = retriever
        self.generator = generator
        self.filters = filters or {}
        self.max_security_level = max_security_level

    def answer(self, question: str) -> dict[str, Any]:
        question = question.strip()
        if not question:
            raise ValueError("La pregunta no puede estar vacia.")
        results = self.retriever.search(question, filters=self.filters, max_security_level=self.max_security_level)
        answer = self.generator.answer(question, results)
        return {
            "question": answer.question,
            "answer": answer.answer,
            "model": answer.model,
            "sources": [asdict(source) for source in answer.sources],
            "omitted_chunks": answer.omitted_chunks,
            "retrieved": [_retrieved_result(result) for result in results],
            "diagnostics": asdict(self.retriever.last_diagnostics),
        }


def build_chat_ui_server(
    retriever: HybridRetriever,
    generator: OpenAIRAGGenerator,
    *,
    host: str = "127.0.0.1",
    port: int = 7860,
    filters: dict[str, Any] | None = None,
    max_security_level: int | None = None,
) -> ThreadingHTTPServer:
    app = ChatUIApp(retriever, generator, filters=filters, max_security_level=max_security_level)
    return ThreadingHTTPServer((host, port), _handler_factory(app))


def server_url(server: ThreadingHTTPServer) -> str:
    host, port = server.server_address[:2]
    display_host = "127.0.0.1" if host in {"", "0.0.0.0", "::"} else str(host)
    return f"http://{display_host}:{port}"


def serve_chat_ui_server(
    server: ThreadingHTTPServer,
    *,
    public_url: str | None = None,
    open_browser: bool = False,
) -> None:
    local_url = server_url(server)
    print(f"Interfaz chat RAG disponible en {local_url}")
    if public_url:
        print(f"Enlace publico ngrok: {public_url}")
    print("Pulsa Ctrl+C para detener el servidor.")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(public_url or local_url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


def run_chat_ui(
    retriever: HybridRetriever,
    generator: OpenAIRAGGenerator,
    *,
    host: str = "127.0.0.1",
    port: int = 7860,
    filters: dict[str, Any] | None = None,
    max_security_level: int | None = None,
    open_browser: bool = False,
) -> None:
    server = build_chat_ui_server(
        retriever,
        generator,
        host=host,
        port=port,
        filters=filters,
        max_security_level=max_security_level,
    )
    serve_chat_ui_server(server, open_browser=open_browser)


def _handler_factory(app: ChatUIApp):
    class ChatUIHandler(BaseHTTPRequestHandler):
        server_version = "RAGChatUI/1.0"

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in {"/", "/index.html"}:
                self._send_text(INDEX_HTML, "text/html; charset=utf-8")
                return
            if path == "/health":
                self._send_json({"ok": True})
                return
            asset = _asset_response(path)
            if asset is not None:
                body, content_type = asset
                self._send_text(body, content_type)
                return
            self._send_json({"error": "Ruta no encontrada."}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path != "/api/answer":
                self._send_json({"error": "Ruta no encontrada."}, HTTPStatus.NOT_FOUND)
                return
            try:
                payload = self._read_json()
                question = str(payload.get("question") or "").strip()
                response = app.answer(question)
                self._send_json(response)
            except Exception as exc:
                logger.exception("Fallo atendiendo pregunta desde chat-ui")
                self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, format: str, *args: object) -> None:
            logger.info("%s - %s", self.address_string(), format % args)

        def _read_json(self) -> dict[str, Any]:
            content_length = int(self.headers.get("Content-Length") or "0")
            if content_length <= 0:
                return {}
            raw = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("El cuerpo de la peticion debe ser un objeto JSON.")
            return data

        def _send_text(self, body: str, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
            encoded = body.encode("utf-8")
            self.send_response(int(status))
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(int(status))
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ChatUIHandler


def _asset_response(path: str) -> tuple[str, str] | None:
    assets = {
        "/assets/styles.css": ("styles.css", "text/css; charset=utf-8"),
        "/assets/app.js": ("app.js", "application/javascript; charset=utf-8"),
    }
    match = assets.get(path)
    if match is None:
        return None
    filename, content_type = match
    return (ASSET_DIR / filename).read_text(encoding="utf-8"), content_type


def _retrieved_result(result: dict[str, Any]) -> dict[str, Any]:
    metadata = result.get("metadata") or {}
    fusion = result.get("fusion") or {}
    return {
        "chunk_id": result.get("chunk_id"),
        "document_id": result.get("document_id"),
        "source_file": result.get("source_file"),
        "rank": result.get("rank"),
        "score": result.get("score"),
        "retriever": result.get("retriever"),
        "pages": metadata.get("pages") or [],
        "section_path": metadata.get("section_path") or [],
        "content": result.get("content") or "",
        "fusion": {
            "bm25_rank": fusion.get("bm25_rank"),
            "embedding_rank": fusion.get("embedding_rank"),
            "rrf_score": fusion.get("rrf_score"),
            "reranker_score": result.get("reranker_score"),
        },
    }
