"""
XLSX extraction.

One unit per worksheet (spec section 5: "workbook, worksheet, cell ranges,
tables"). Row-level or range-level chunking of very large sheets is a
Phase 5 concern (real chunk-size limits); this phase's job is just to get
a faithful, provenance-tagged rendering of each sheet's used range out.
Very large sheets are truncated with a visible note rather than silently
dropped or left to blow up memory.
"""
from openpyxl import load_workbook

from app.ingestion.extractors.base import ExtractedUnit, ExtractionError, ExtractionResult

_MAX_ROWS_PER_SHEET = 500


def _cell_display(value) -> str:
    return "" if value is None else str(value)


def extract(file_path: str) -> ExtractionResult:
    try:
        workbook = load_workbook(file_path, data_only=True, read_only=True)
    except Exception as exc:
        raise ExtractionError(f"Could not open XLSX: {exc}") from exc

    units: list[ExtractedUnit] = []

    for sheet in workbook.worksheets:
        rows_rendered: list[str] = []
        row_count = 0
        truncated = False

        for row in sheet.iter_rows(values_only=True):
            if all(v is None for v in row):
                continue
            row_count += 1
            if row_count > _MAX_ROWS_PER_SHEET:
                truncated = True
                break
            rows_rendered.append(" | ".join(_cell_display(v) for v in row))

        if not rows_rendered:
            continue

        content = "\n".join(rows_rendered)
        if truncated:
            content += f"\n... (truncated after {_MAX_ROWS_PER_SHEET} rows)"

        used_range = sheet.calculate_dimension() if hasattr(sheet, "calculate_dimension") else None

        units.append(
            ExtractedUnit(
                content=content,
                modality="spreadsheet",
                sheet_name=sheet.title,
                cell_range=used_range,
            )
        )

    workbook.close()

    if not units:
        raise ExtractionError("No non-empty worksheets found in this XLSX.")

    return ExtractionResult(units=units, document_modality="spreadsheet")
