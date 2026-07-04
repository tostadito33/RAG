from __future__ import annotations

import threading
import webbrowser
from typing import Any

from src.generation.openai.generator import OpenAIRAGGenerator
from src.retrieval.hybrid.chat_ui import build_chat_ui_server, server_url
from src.retrieval.hybrid.ngrok import NgrokConfig, start_ngrok_tunnel
from src.retrieval.hybrid.retriever import HybridRetriever


def run_chat_ui_with_ngrok(
    retriever: HybridRetriever,
    generator: OpenAIRAGGenerator,
    *,
    host: str = "127.0.0.1",
    port: int = 7860,
    filters: dict[str, Any] | None = None,
    max_security_level: int | None = None,
    open_browser: bool = False,
    ngrok_bin: str = "ngrok",
    ngrok_api_url: str = "http://127.0.0.1:4040",
    ngrok_region: str | None = None,
    ngrok_domain: str | None = None,
    ngrok_startup_timeout: float = 30.0,
) -> None:
    server = build_chat_ui_server(
        retriever,
        generator,
        host=host,
        port=port,
        filters=filters,
        max_security_level=max_security_level,
    )
    bound_port = int(server.server_address[1])
    tunnel = start_ngrok_tunnel(
        NgrokConfig(
            host=host,
            port=bound_port,
            executable=ngrok_bin,
            api_url=ngrok_api_url,
            region=ngrok_region,
            domain=ngrok_domain,
            startup_timeout_seconds=ngrok_startup_timeout,
        )
    )
    local_url = server_url(server)
    print(f"Interfaz chat RAG disponible en {local_url}")
    print(f"Enlace publico ngrok: {tunnel.public_url}")
    print("Pulsa Ctrl+C para detener el servidor y cerrar el tunel ngrok.")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(tunnel.public_url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
        tunnel.close()
