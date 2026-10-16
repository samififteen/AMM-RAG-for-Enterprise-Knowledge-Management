"""
OCR wrapper.

Kept as a single choke point so every extractor that needs OCR (scanned
PDFs, standalone images) fails the same clear way if Tesseract isn't
installed on the host, instead of a raw pytesseract traceback.
"""
import pytesseract
from PIL import Image

from app.core.config import get_settings

settings = get_settings()


class OcrUnavailableError(Exception):
    def __init__(self):
        super().__init__(
            "OCR is enabled (OCR_ENABLED=true) but the Tesseract binary "
            "is not installed or not on PATH. Install it (e.g. `apt-get "
            "install tesseract-ocr`) or set OCR_ENABLED=false."
        )


def run_ocr(image: Image.Image) -> str:
    if not settings.OCR_ENABLED:
        return ""
    try:
        return pytesseract.image_to_string(image).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise OcrUnavailableError() from exc
