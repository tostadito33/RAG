from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RetrievalDiagnostics:
    bm25_count: int = 0
    embedding_count: int = 0
    hybrid_count: int = 0
    reranked_count: int = 0
    warnings: list[str] = field(default_factory=list)
    timings: dict[str, float] = field(default_factory=dict)


RetrievalResult = dict[str, Any]
