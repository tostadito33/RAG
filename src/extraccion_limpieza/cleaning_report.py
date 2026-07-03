from __future__ import annotations

from pydantic import BaseModel, Field


class HeadingAdjustment(BaseModel):
    from_: str = Field(alias="from")
    to: str
    reason: str


class CleaningReport(BaseModel):
    document_id: str | None = None
    source_file: str | None = None
    input_file: str = "document_raw.md"
    output_file: str = "document_limpio.md"
    cleaning_version: str = "1.0"
    status: str = "success"
    removed_html_comments: int = 0
    removed_footers: list[str] = Field(default_factory=list)
    removed_page_numbers: list[str] = Field(default_factory=list)
    decorative_elements_removed: list[str] = Field(default_factory=list)
    visual_elements_kept: list[str] = Field(default_factory=list)
    heading_adjustments: list[HeadingAdjustment] = Field(default_factory=list)
    tables_detected: int = 0
    tables_converted_to_semantic_sections: int = 0
    tables_kept_as_markdown: int = 0
    broken_tables_repaired: int = 0
    table_classifications: list[dict[str, str]] = Field(default_factory=list)
    critical_tokens_before: int = 0
    critical_tokens_after: int = 0
    missing_critical_tokens: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

