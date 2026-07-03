from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from src.extraccion_limpieza.security import SECURITY_LEVELS


@dataclass(frozen=True)
class Settings:
    project_root: Path
    openai_api_key: str
    extraction_model: str
    pdf_input_dir: Path
    output_dir: Path
    page_render_dpi: int
    max_retries: int
    request_timeout: float
    extraction_mode: str
    page_prompt_path: Path
    structure_prompt_path: Path
    max_failed_page_ratio: float
    default_security_level: str
    document_registry_path: Path
    skip_duplicates: bool
    cleaning_single_pass_max_chars: int = 120_000
    cleaning_batch_max_chars: int = 60_000


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw else default


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "si", "s"}


def load_settings(model_override: str | None = None, require_api_key: bool = True) -> Settings:
    root = Path.cwd()
    load_dotenv(root / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if require_api_key and not api_key:
        raise RuntimeError("Falta OPENAI_API_KEY en .env o en variables de entorno.")

    mode = os.getenv("EXTRACTION_MODE", "page_image").strip()
    if mode not in {"page_image", "page_pdf"}:
        raise ValueError("EXTRACTION_MODE debe ser 'page_image' o 'page_pdf'.")

    default_security_level = os.getenv("DEFAULT_SECURITY_LEVEL", "D").strip().upper()
    if default_security_level not in SECURITY_LEVELS:
        valid = ", ".join(SECURITY_LEVELS)
        raise ValueError(f"DEFAULT_SECURITY_LEVEL invalido: {default_security_level}. Valores validos: {valid}.")

    output_dir = root / os.getenv("OUTPUT_DIR", "outputs")
    registry_path = root / os.getenv("DOCUMENT_REGISTRY_PATH", str(output_dir / "document_registry.json"))

    return Settings(
        project_root=root,
        openai_api_key=api_key,
        extraction_model=model_override or os.getenv("OPENAI_EXTRACTION_MODEL", "gpt-5.4-mini"),
        pdf_input_dir=root / os.getenv("PDF_INPUT_DIR", "PDFs"),
        output_dir=output_dir,
        page_render_dpi=_int_env("PAGE_RENDER_DPI", 220),
        max_retries=_int_env("MAX_RETRIES", 3),
        request_timeout=_float_env("REQUEST_TIMEOUT", 120.0),
        extraction_mode=mode,
        page_prompt_path=root / "prompts" / "page_extraction_prompt.txt",
        structure_prompt_path=root / "prompts" / "document_structure_prompt.txt",
        max_failed_page_ratio=_float_env("MAX_FAILED_PAGE_RATIO", 0.5),
        default_security_level=default_security_level,
        document_registry_path=registry_path,
        skip_duplicates=_bool_env("SKIP_DUPLICATES", True),
        cleaning_single_pass_max_chars=_int_env("CLEANING_SINGLE_PASS_MAX_CHARS", 120_000),
        cleaning_batch_max_chars=_int_env("CLEANING_BATCH_MAX_CHARS", 60_000),
    )

