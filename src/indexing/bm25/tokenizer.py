from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from src.indexing.bm25.config import DEFAULT_TOKENIZER_VERSION


MINIMAL_STOPWORDS = {
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "unos",
    "unas",
    "de",
    "del",
    "y",
    "o",
    "a",
}


@dataclass(frozen=True)
class SpanishBM25Tokenizer:
    """Simple deterministic tokenizer for Spanish business documents."""

    normalize_accents: bool = True
    use_stopwords: bool = False
    stopwords: set[str] = field(default_factory=lambda: MINIMAL_STOPWORDS)
    version: str = DEFAULT_TOKENIZER_VERSION

    def tokenize(self, text: str) -> list[str]:
        text = _repair_mojibake(text or "").lower()
        if self.normalize_accents:
            text = _strip_accents(text)
        tokens = re.findall(r"[a-z0-9]+(?:[_-][a-z0-9]+)*|[a-z]{2,}\d+[a-z0-9_/-]*|\d+(?:[.,]\d+)?%?", text)
        if self.use_stopwords:
            tokens = [token for token in tokens if token not in self.stopwords]
        return [token for token in tokens if len(token) > 1 or token.isdigit()]


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _repair_mojibake(text: str) -> str:
    try:
        return text.encode("latin1").decode("utf-8")
    except UnicodeError:
        return text
