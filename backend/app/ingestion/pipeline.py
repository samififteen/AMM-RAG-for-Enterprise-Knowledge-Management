"""
Extraction dispatch.

Maps a Document's `file_type` (the extension, without the dot — see
app/ingestion/validation.py) to the extractor that knows how to read it.
Adding support for a new format later means adding one line here, not
touching the pipeline or service that calls it.
"""
from app.ingestion.extractors import (
    docx_extractor,
    image_extractor,
    pdf_extractor,
    pptx_extractor,
    text_extractor,
    xlsx_extractor,
)
from app.ingestion.extractors.base import ExtractionError, ExtractionResult

_EXTRACTORS = {
    "pdf": pdf_extractor.extract,
    "docx": docx_extractor.extract,
    "pptx": pptx_extractor.extract,
    "xlsx": xlsx_extractor.extract,
    "txt": text_extractor.extract,
    "md": text_extractor.extract,
    "png": image_extractor.extract,
    "jpg": image_extractor.extract,
    "jpeg": image_extractor.extract,
}


class UnsupportedFileTypeForExtractionError(ExtractionError):
    pass


def extract_document(file_path: str, file_type: str) -> ExtractionResult:
    extractor = _EXTRACTORS.get(file_type.lower())
    if extractor is None:
        raise UnsupportedFileTypeForExtractionError(
            f"No extractor registered for file type '.{file_type}'."
        )
    return extractor(file_path)
