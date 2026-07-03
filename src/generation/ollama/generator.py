from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable, Iterator
from typing import Protocol

from src.generation.ollama.client import ChatMessage, OllamaClient
from src.generation.ollama.config import OllamaGenerationConfig
from src.generation.ollama.context import EvidenceContext, EvidenceSource, build_evidence_context


class ChatClient(Protocol):
    def chat(self, messages: list[ChatMessage]) -> str:
        ...


class StreamingChatClient(ChatClient, Protocol):
    def chat_stream(self, messages: list[ChatMessage]) -> Iterator[str]:
        ...


@dataclass(frozen=True)
class RAGAnswer:
    question: str
    answer: str
    sources: list[EvidenceSource]
    model: str
    omitted_chunks: int = 0


class OllamaRAGGenerator:
    def __init__(self, config: OllamaGenerationConfig, client: ChatClient | None = None) -> None:
        self.config = config
        self.client = client or OllamaClient(config)

    def answer(
        self,
        question: str,
        retrieved_chunks: list[dict],
        on_token: Callable[[str], None] | None = None,
    ) -> RAGAnswer:
        question = question.strip()
        if not question:
            raise ValueError("La pregunta no puede estar vacia.")
        evidence = build_evidence_context(retrieved_chunks, self.config)
        if len(evidence.sources) < self.config.min_sources:
            return RAGAnswer(
                question=question,
                answer="No he encontrado contexto suficiente en los chunks recuperados para responder con fiabilidad.",
                sources=[],
                model=self.config.model,
                omitted_chunks=evidence.omitted_chunks,
            )
        messages = [
            ChatMessage(role="system", content=_system_prompt()),
            ChatMessage(role="user", content=_user_prompt(question, evidence)),
        ]
        answer = self._chat(messages, on_token=on_token)
        return RAGAnswer(
            question=question,
            answer=answer,
            sources=evidence.sources,
            model=self.config.model,
            omitted_chunks=evidence.omitted_chunks,
        )

    def _chat(self, messages: list[ChatMessage], *, on_token: Callable[[str], None] | None) -> str:
        if on_token is None or not hasattr(self.client, "chat_stream"):
            answer = self.client.chat(messages)
            if on_token is not None:
                on_token(answer)
            return answer

        parts = []
        for token in self.client.chat_stream(messages):
            parts.append(token)
            on_token(token)
        return "".join(parts).strip()


def _system_prompt() -> str:
    return (
        "Eres un asistente RAG empresarial. Responde en espanol, con precision y criterio profesional. "
        "Usa exclusivamente el CONTEXTO proporcionado. No inventes datos, importes, fechas, clausulas, rutas, "
        "usuarios, URLs ni condiciones que no aparezcan en el contexto. Si la evidencia es parcial, dilo de forma "
        "clara. Argumenta la respuesta explicando que fragmentos sustentan cada conclusion. Cita las fuentes con "
        "marcadores como [S1] o [S2] en las frases relevantes. Si varias fuentes se contradicen, menciona la "
        "contradiccion y no la resuelvas por intuicion."
    )


def _user_prompt(question: str, evidence: EvidenceContext) -> str:
    return (
        "CONTEXTO RECUPERADO\n"
        f"{evidence.text}\n\n"
        "PREGUNTA\n"
        f"{question}\n\n"
        "INSTRUCCIONES DE RESPUESTA\n"
        "- Empieza con una respuesta directa.\n"
        "- Despues justifica la respuesta con los datos relevantes del contexto.\n"
        "- Incluye citas [S1], [S2], etc. junto a cada afirmacion importante.\n"
        "- Si el contexto no permite responder una parte, indicalo explicitamente.\n"
        "- No incluyas una bibliografia inventada; las fuentes disponibles son solo los marcadores del contexto."
    )

