from __future__ import annotations


def validate_extraction_result(total_pages: int, extracted_pages: int, failed_pages: list[int], max_failed_page_ratio: float) -> list[str]:
    if total_pages <= 0:
        raise RuntimeError("El PDF no tiene paginas procesables.")
    if extracted_pages == 0:
        raise RuntimeError("Todas las paginas fallaron durante la extraccion. Se cancela la limpieza para no generar documentos vacios.")
    failed_ratio = len(failed_pages) / total_pages
    if failed_ratio > max_failed_page_ratio:
        raise RuntimeError(
            "Demasiadas paginas fallaron durante la extraccion "
            f"({len(failed_pages)}/{total_pages}, umbral={max_failed_page_ratio:.2f})."
        )
    return [f"Paginas con fallo de extraccion: {failed_pages}"] if failed_pages else []

