from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, field_validator

SecurityLevel = Literal["A", "B", "C", "D"]

SECURITY_LEVELS: tuple[str, ...] = ("A", "B", "C", "D")
SECURITY_ALIASES = {
    "public": "A",
    "internal": "B",
    "confidential": "C",
    "restricted": "D",
}
SECURITY_DETAILS = {
    "A": {"level_id": 0, "label": "public"},
    "B": {"level_id": 1, "label": "internal"},
    "C": {"level_id": 2, "label": "confidential"},
    "D": {"level_id": 3, "label": "restricted"},
}


class SecurityMetadata(BaseModel):
    level: SecurityLevel = "D"
    level_id: int = 3
    label: str = "restricted"
    classification_source: str = "manual"
    classification_confidence: str = "high"

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, value: object) -> str:
        raw = str(value or "D").strip()
        normalized = SECURITY_ALIASES.get(raw.lower(), raw.upper())
        if normalized not in SECURITY_LEVELS:
            valid = ", ".join((*SECURITY_LEVELS, *SECURITY_ALIASES))
            raise ValueError(f"Nivel de seguridad invalido: {value}. Valores validos: {valid}.")
        return normalized

    def model_post_init(self, __context: object) -> None:
        details = SECURITY_DETAILS[self.level]
        self.level_id = details["level_id"]
        self.label = details["label"]


def security_from_level(level: str | None = None) -> SecurityMetadata:
    return SecurityMetadata(level=level or "D")


def security_summary(security: SecurityMetadata) -> dict:
    return {
        "level": security.level,
        "level_id": security.level_id,
        "label": security.label,
    }

