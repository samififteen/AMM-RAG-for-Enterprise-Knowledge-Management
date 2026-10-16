"""
PDF extraction.

One unit per page (page boundaries preserved, per spec section 5), plus a
separate unit per detected table. A page with no extractable text is
treated as scanned and OCR'd via app/ingestion/ocr.py — this is what
spec section 3/4 means by "for scanned PDFs, perform OCR when text
extraction is insufficient".

Heading detection is a font-size heuristic (largest span on the page,
if noticeably bigger than the page's median span size) — good enough to
label a page's `section`, not a layout-perfect outline extractor.
"""
import io

import fitz  # PyMuPDF
from PIL import Image

from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult
from app.ingestion.ocr import run_ocr

_HEADING_SIZE_RATIO = 1.25  # heading span must be this much bigger than the page median


def _detect_heading(page: fitz.Page) -> str | None:
    try:
        page_dict = page.get_text("dict")
    except Exception:
        return None

    sizes: list[float] = []
    spans_by_size: list[tuple[float, str]] = []
    for block in page_dict.get("blocks", []):
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                text = span.get("text", "").strip()
                if not text:
                    continue
                sizes.append(span["size"])
                spans_by_size.append((span["size"], text))

    if not sizes:
        return None

    sizes.sort()
    median = sizes[len(sizes) // 2]
    candidates = [t for s, t in spans_by_size if s >= median * _HEADING_SIZE_RATIO]
    return candidates[0][:255] if candidates else None


def _extract_tables(page: fitz.Page, page_number: int) -> list[ExtractedUnit]:
    units: list[ExtractedUnit] = []
    try:
        tables = page.find_tables()
    except Exception:
        return units

    for table in tables.tables:
        try:
            rows = table.extract()
        except Exception:
            continue
        rendered = "\n".join(
            " | ".join(cell or "" for cell in row) for row in rows
        )
        if rendered.strip():
            units.append(
                ExtractedUnit(
                    content=rendered,
                    modality="table",
                    page_number=page_number,
                )
            )
    return units


def extract(file_path: str) -> ExtractionResult:
    try:
        doc = fitz.open(file_path)
    except Exception as exc:
        raise ExtractionError(f"Could not open PDF: {exc}") from exc

    units: list[ExtractedUnit] = []
    scanned_pages = 0
    total_pages = len(doc)

    try:
        for i, page in enumerate(doc):
            page_number = i + 1
            text = page.get_text().strip()

            if text:
                heading = _detect_heading(page)
                units.append(
                    ExtractedUnit(
                        content=text,
                        modality="text",
                        page_number=page_number,
                        section=heading,
                    )
                )
            else:
                scanned_pages += 1
                pix = page.get_pixmap(dpi=200)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = run_ocr(image)
                if ocr_text:
                    units.append(
                        ExtractedUnit(
                            content=ocr_text,
                            modality="scanned_document",
                            page_number=page_number,
                        )
                    )

            units.extend(_extract_tables(page, page_number))
    finally:
        doc.close()

    if not units:
        raise ExtractionError(
            "No extractable text, OCR text, or tables found in this PDF."
        )

    document_modality = "scanned_document" if scanned_pages == total_pages else "text"
    warning = (
        f"{scanned_pages} of {total_pages} page(s) had no embedded text and were OCR'd."
        if scanned_pages
        else None
    )
    return ExtractionResult(units=units, document_modality=document_modality, warning=warning)
