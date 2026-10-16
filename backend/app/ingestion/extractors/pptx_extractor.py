"""
PPTX extraction.

One text unit per slide (title + body concatenated), plus separate units
for any tables and speaker notes on that slide — all carrying the same
`slide_number` so citations can point at "Slide 4" (spec section 5/10).
"""
from pptx import Presentation

from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult


def extract(file_path: str) -> ExtractionResult:
    try:
        presentation = Presentation(file_path)
    except Exception as exc:
        raise ExtractionError(f"Could not open PPTX: {exc}") from exc

    units: list[ExtractedUnit] = []

    for i, slide in enumerate(presentation.slides):
        slide_number = i + 1
        title_text = ""
        body_texts: list[str] = []

        for shape in slide.shapes:
            if shape.has_table:
                rows = [[cell.text.strip() for cell in row.cells] for row in shape.table.rows]
                rendered = "\n".join(" | ".join(row) for row in rows if any(row))
                if rendered.strip():
                    units.append(
                        ExtractedUnit(content=rendered, modality="table", slide_number=slide_number)
                    )
                continue

            if not shape.has_text_frame:
                continue
            text = shape.text_frame.text.strip()
            if not text:
                continue
            if shape == slide.shapes.title:
                title_text = text
            else:
                body_texts.append(text)

        slide_content = "\n".join(filter(None, [title_text, *body_texts])).strip()
        if slide_content:
            units.append(
                ExtractedUnit(
                    content=slide_content,
                    modality="presentation",
                    slide_number=slide_number,
                    section=title_text or None,
                )
            )

        if slide.has_notes_slide:
            notes_text = slide.notes_slide.notes_text_frame.text.strip()
            if notes_text:
                units.append(
                    ExtractedUnit(
                        content=notes_text,
                        modality="text",
                        slide_number=slide_number,
                        section="Speaker Notes",
                    )
                )

    if not units:
        raise ExtractionError("No extractable slide content found in this PPTX.")

    return ExtractionResult(units=units, document_modality="presentation")
