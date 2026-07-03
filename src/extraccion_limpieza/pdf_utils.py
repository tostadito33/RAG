from __future__ import annotations

import base64
import re
import tempfile
from pathlib import Path

import fitz


def safe_document_slug(pdf_path: Path) -> str:
    slug = re.sub(r"[^\w.-]+", "_", pdf_path.stem, flags=re.UNICODE).strip("._")
    return slug or "documento"


def list_pdfs(pdf_dir: Path) -> list[Path]:
    if not pdf_dir.exists():
        return []
    return sorted(pdf_dir.glob("*.pdf"))


def page_count(pdf_path: Path) -> int:
    with fitz.open(pdf_path) as doc:
        return doc.page_count


def render_page_to_png(pdf_path: Path, page_number: int, dpi: int) -> bytes:
    with fitz.open(pdf_path) as doc:
        page = doc.load_page(page_number - 1)
        matrix = fitz.Matrix(dpi / 72, dpi / 72)
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        return pixmap.tobytes("png")


def extract_single_page_pdf(pdf_path: Path, page_number: int) -> bytes:
    with fitz.open(pdf_path) as source:
        with fitz.open() as target:
            target.insert_pdf(source, from_page=page_number - 1, to_page=page_number - 1)
            return target.tobytes()


def extract_page_text(pdf_path: Path, page_number: int) -> str:
    with fitz.open(pdf_path) as doc:
        page = doc.load_page(page_number - 1)
        return page.get_text("text")


def data_url(mime_type: str, payload: bytes) -> str:
    encoded = base64.b64encode(payload).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def temp_payload_file(suffix: str, payload: bytes) -> Path:
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        handle.write(payload)
        return Path(handle.name)
    finally:
        handle.close()

