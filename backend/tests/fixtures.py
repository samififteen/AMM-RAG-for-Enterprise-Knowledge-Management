"""
Real file fixtures for tests.

These are genuinely valid files (a real PDF with real text, a real DOCX
with real headings, etc.) built with the same libraries the app itself
uses to read them — not hand-rolled byte strings — so extraction tests
prove the actual parser works, not just that a magic byte matched.
"""
import io
import os
import zipfile

# The rendered-text fixtures below need a real TrueType font. Look for one
# that actually exists on this machine instead of hard-coding a single OS's
# path (the original Linux-only path made the OCR fixtures fail on Windows).
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
    "C:/Windows/Fonts/arialbd.ttf",                         # Windows
    "C:/Windows/Fonts/arial.ttf",                           # Windows
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",    # macOS
]

DEJAVU_SANS_BOLD = next((p for p in _FONT_CANDIDATES if os.path.exists(p)), "")


def load_font(size: int):
    """A bold sans font available on this host, falling back to Pillow's
    bundled default font so the fixtures render identically on any OS."""
    from PIL import ImageFont

    if DEJAVU_SANS_BOLD:
        try:
            return ImageFont.truetype(DEJAVU_SANS_BOLD, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow without a sized default font
        return ImageFont.load_default()


def valid_pdf_bytes(pages: list[str] | None = None) -> bytes:
    """A real, multi-page PDF with real extractable text, built with
    the same PyMuPDF the app uses to read PDFs."""
    import fitz

    pages = pages or ["This is a test PDF document.\nIt has real extractable text."]
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def scanned_pdf_bytes() -> bytes:
    """A PDF with a page containing only a rendered image of text (no
    embedded text layer) — exercises the OCR fallback path."""
    import fitz
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (600, 150), "white")
    draw = ImageDraw.Draw(image)
    font = load_font(36)
    draw.text((20, 50), "SCANNED PAGE TEXT", fill="black", font=font)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    doc = fitz.open()
    page = doc.new_page(width=600, height=150)
    page.insert_image(fitz.Rect(0, 0, 600, 150), stream=buffer.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


def corrupt_pdf_bytes() -> bytes:
    """Passes the %PDF- magic-byte sniff but isn't a real, parseable PDF."""
    return b"%PDF-1.4\nthis is not a real pdf structure at all\n%%EOF"


def valid_docx_bytes() -> bytes:
    """A real DOCX with a heading, body paragraphs, and a table, built
    with python-docx."""
    import docx

    document = docx.Document()
    document.add_heading("Leave Policy", level=1)
    document.add_paragraph("Employees are entitled to 20 days of annual leave per year.")
    document.add_heading("Approval Process", level=1)
    document.add_paragraph("Leave requests must be approved by a direct manager.")

    table = document.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Leave Type"
    table.rows[0].cells[1].text = "Days"
    table.rows[1].cells[0].text = "Annual"
    table.rows[1].cells[1].text = "20"

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def valid_pptx_bytes() -> bytes:
    """A real PPTX with a title+body slide and speaker notes, built with
    python-pptx."""
    from pptx import Presentation

    presentation = Presentation()
    layout = presentation.slide_layouts[1]  # title + content
    slide = presentation.slides.add_slide(layout)
    slide.shapes.title.text = "Q3 Revenue Summary"
    body = slide.placeholders[1]
    body.text_frame.text = "Revenue grew 12% quarter over quarter."
    slide.notes_slide.notes_text_frame.text = "Mention the APAC expansion in the call."

    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def valid_xlsx_bytes() -> bytes:
    """A real XLSX with a small table, built with openpyxl."""
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Revenue"
    sheet.append(["Quarter", "Revenue"])
    sheet.append(["Q1", 100000])
    sheet.append(["Q2", 120000])
    sheet.append(["Q3", 134000])

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def valid_image_with_text_bytes(text: str = "INVOICE 2026") -> bytes:
    """A real PNG with large, high-contrast rendered text — sized and
    fonted for Tesseract to read reliably."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (500, 160), "white")
    draw = ImageDraw.Draw(image)
    font = load_font(40)
    draw.text((20, 60), text, fill="black", font=font)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def valid_ooxml_bytes() -> bytes:
    """A minimal-but-real ZIP container — used where the test only cares
    that the magic-byte layer accepts a real ZIP, not full extraction."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
    return buffer.getvalue()


def plain_text_bytes() -> bytes:
    return (
        b"This is the first paragraph of a plain text document.\n\n"
        b"This is a second, separate paragraph used to test\n"
        b"that paragraph splitting works across multiple lines.\n\n"
        b"A short third paragraph."
    )
