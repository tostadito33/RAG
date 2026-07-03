from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Confidence = Literal["high", "medium", "low"]
PageType = Literal[
    "cover",
    "index",
    "content",
    "legal",
    "commercial",
    "technical",
    "faq",
    "table",
    "brochure",
    "slide",
    "form",
    "code",
    "decorative",
    "closing",
    "mixed",
    "other",
]
BlockType = Literal[
    "title",
    "subtitle",
    "section_heading",
    "subsection_heading",
    "paragraph",
    "bullet_list",
    "table",
    "form_field",
    "image",
    "chart",
    "diagram",
    "screenshot",
    "software_capture",
    "code",
    "header",
    "footer",
    "note",
    "warning",
    "logo",
    "decorative",
    "signature",
    "unknown",
    "other",
]
VisualType = Literal[
    "decorative",
    "logo",
    "photo",
    "icon",
    "icon_group",
    "image",
    "diagram",
    "chart",
    "screenshot",
    "software_capture",
    "infographic",
    "other",
]
Relevance = Literal["high", "medium", "low"]
Visibility = Literal["visible", "html_comment", "hidden_but_metadata"]


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PageSecurityMetadata(StrictBaseModel):
    level: Literal["A", "B", "C", "D"] = "D"


class PageDocumentMetadata(StrictBaseModel):
    document_id: str = ""
    file_hash_sha256: str = ""
    security: PageSecurityMetadata = Field(default_factory=PageSecurityMetadata)


class DocumentBlock(StrictBaseModel):
    block_id: str
    type: BlockType
    heading_level: int | None = Field(default=None, ge=1, le=6)
    text: str = ""
    markdown: str = ""
    confidence: Confidence = "medium"
    is_repeated: bool = False
    is_decorative: bool = False
    should_appear_in_final_markdown: bool = True
    visibility: Visibility = "visible"
    warnings: list[str] = Field(default_factory=list)


class ExtractedTable(StrictBaseModel):
    table_id: str
    title: str | None = None
    markdown: str = ""
    plain_text: str = ""
    confidence: Confidence = "medium"
    warnings: list[str] = Field(default_factory=list)


class VisualElement(StrictBaseModel):
    element_id: str
    type: VisualType
    relevance: Relevance = "medium"
    description: str = ""
    extracted_text: str = ""
    markdown: str = ""
    confidence: Confidence = "medium"
    warnings: list[str] = Field(default_factory=list)


class PageExtraction(StrictBaseModel):
    document_metadata: PageDocumentMetadata | None = None
    document_name: str
    page_number: int = Field(ge=1)
    total_pages: int = Field(ge=1)
    page_type: PageType = "other"
    language: str = ""
    title_candidates: list[str] = Field(default_factory=list)
    blocks: list[DocumentBlock] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    visual_elements: list[VisualElement] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    page_markdown: str = ""


class PageError(StrictBaseModel):
    document_metadata: PageDocumentMetadata | None = None
    document_name: str
    page_number: int
    total_pages: int
    error: str
    warnings: list[str] = Field(default_factory=list)
    page_markdown: str = ""


class DetectedSection(StrictBaseModel):
    title: str
    level: int = Field(ge=1, le=6)
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)


class SectionNode(StrictBaseModel):
    title: str
    level: int = Field(ge=1, le=6)
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)
    children: list["SectionNode"] = Field(default_factory=list)


class DocumentStructure(StrictBaseModel):
    document_title: str
    sections: list[SectionNode] = Field(default_factory=list)
    decorative_pages: list[int] = Field(default_factory=list)
    cover_pages: list[int] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    detected_sections: list[DetectedSection] = Field(default_factory=list)
    repeated_headers: list[str] = Field(default_factory=list)
    repeated_footers: list[str] = Field(default_factory=list)
    global_warnings: list[str] = Field(default_factory=list)


class ValidationReport(BaseModel):
    document_id: str | None = None
    file_hash_sha256: str | None = None
    security_summary: dict | None = None
    duplicate_check: dict | None = None
    document_name: str
    total_pages: int
    successful_pages: int
    failed_pages: int
    pages_with_warnings: int
    low_confidence_blocks: int
    missing_critical_tokens: list[dict] = Field(default_factory=list)
    model: str
    estimated_cost: float | None = None
    warnings: list[str] = Field(default_factory=list)

