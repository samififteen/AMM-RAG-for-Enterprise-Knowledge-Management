"""
DOCX extraction.

Paragraphs are grouped under the most recent heading seen (spec section 5:
"headings, paragraphs, tables" for DOCX) so each unit's `section` reflects
where it sits in the document, not just a raw paragraph index.
"""
import docx

from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult


def extract(file_path: str) -> ExtractionResult:
    try:
        document = docx.Document(file_path)
    except Exception as exc:
        raise ExtractionError(f"Could not open DOCX: {exc}") from exc

    units: list[ExtractedUnit] = []
    current_heading: str | None = None

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        if paragraph.style and paragraph.style.name and paragraph.style.name.lower().startswith("heading"):
            current_heading = text[:255]
            continue
        units.append(ExtractedUnit(content=text, modality="text", section=current_heading))

    for table in document.tables:
        rows = [[cell.text.strip() for cell in row.cells] for row in table.rows]
        rendered = "\n".join(" | ".join(row) for row in rows if any(row))
        if rendered.strip():
            units.append(ExtractedUnit(content=rendered, modality="table", section=current_heading))

    if not units:
        raise ExtractionError("No extractable paragraphs or tables found in this DOCX.")

    return ExtractionResult(units=units, document_modality="text")
