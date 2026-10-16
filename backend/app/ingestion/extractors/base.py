"""
Shared extraction types.

Every extractor (pdf, docx, pptx, xlsx, txt, image) returns an
`ExtractionResult` built from these — regardless of file format, the rest
of the pipeline (app/ingestion/pipeline.py, app/services/extraction_service.py)
only ever deals with this one shape. This is what keeps
"never lose source information during chunking" (spec section 4) uniform
across formats instead of five different ad-hoc structures.
"""
from dataclasses import dataclass, field


class ExtractionError(Exception):
    """Raised when a file's content cannot be parsed at all (corrupt,
    truncated, or genuinely not the format its magic bytes suggested)."""


@dataclass
class ExtractedUnit:
    content: str
    modality: str
    page_number: int | None = None
    section: str | None = None
    slide_number: int | None = None
    sheet_name: str | None = None
    cell_range: str | None = None


@dataclass
class ExtractionResult:
    units: list[ExtractedUnit] = field(default_factory=list)
    document_modality: str = "text"
    warning: str | None = None
