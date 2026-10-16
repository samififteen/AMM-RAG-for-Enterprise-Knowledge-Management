"""
Image extraction.

Unlike PDFs (which try the embedded text layer first and only OCR when
that's empty), a standalone image has no text layer at all — OCR is the
only path (spec section 3/6: "images: OCR text, image metadata").
"""
from PIL import Image

from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult
from app.ingestion.ocr import run_ocr


def extract(file_path: str) -> ExtractionResult:
    try:
        image = Image.open(file_path)
        image.load()
    except Exception as exc:
        raise ExtractionError(f"Could not open image: {exc}") from exc

    ocr_text = run_ocr(image)
    width, height = image.size

    if not ocr_text:
        # Not an error — plenty of real images are legitimately non-
        # textual (a photo, a logo). Record that, don't fail the upload.
        content = f"[Image, {width}x{height}px. No text detected by OCR.]"
        warning = "OCR found no text in this image."
    else:
        content = ocr_text
        warning = None

    unit = ExtractedUnit(content=content, modality="image")
    return ExtractionResult(units=[unit], document_modality="image", warning=warning)
