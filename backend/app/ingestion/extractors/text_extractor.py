"""
TXT / Markdown extraction.

Split on blank lines into paragraph-level units (spec section 3: "TXT/
Markdown: standard Python processing"). No heading/table structure to
detect — Markdown heading-aware splitting would be a nice enhancement but
isn't required by the spec, so it's left as plain paragraphs for now
rather than half-implemented.
"""
from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult


def extract(file_path: str) -> ExtractionResult:
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except Exception as exc:
        raise ExtractionError(f"Could not read text file: {exc}") from exc

    paragraphs = [p.strip() for p in raw.split("\n\n") if p.strip()]
    if not paragraphs:
        raise ExtractionError("This text file has no non-empty content.")

    units = [
        ExtractedUnit(content=p, modality="text", section=f"Paragraph {i + 1}")
        for i, p in enumerate(paragraphs)
    ]
    return ExtractionResult(units=units, document_modality="text")
