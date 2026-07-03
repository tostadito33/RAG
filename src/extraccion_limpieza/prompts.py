from __future__ import annotations

from pathlib import Path
from string import Template


class PromptTemplateError(ValueError):
    pass


def load_prompt(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"No se encontro el prompt: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise PromptTemplateError(f"El prompt esta vacio: {path}")
    return text


def render_prompt(template_text: str, **values: object) -> str:
    try:
        return Template(template_text).substitute({key: str(value) for key, value in values.items()})
    except KeyError as exc:
        missing = str(exc).strip("'")
        raise PromptTemplateError(f"Falta la variable '${missing}' en los datos del prompt.") from exc

