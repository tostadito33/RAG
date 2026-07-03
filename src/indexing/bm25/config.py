from __future__ import annotations

from dataclasses import dataclass


INDEX_VERSION = "1.0"
DEFAULT_TOKENIZER_VERSION = "spanish_simple_v1"


@dataclass(frozen=True)
class BM25Config:
    index_version: str = INDEX_VERSION
    tokenizer_version: str = DEFAULT_TOKENIZER_VERSION
    field_used: str = "content_for_bm25"
    normalize_accents: bool = True
    use_stopwords: bool = False
    min_chars: int = 20
    min_tokens: int = 3
