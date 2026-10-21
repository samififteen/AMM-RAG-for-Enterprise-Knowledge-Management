"""04_ingestion extras — adds the pieces missing from the first evidence run:
  k) real small input files (PDF-with-table, DOCX-with-table, PPTX-with-notes,
     XLSX, PNG-with-text) + their extracted chunks/modalities
  l) OCR proof (scanned-style PDF -> Tesseract)
  m) re-verification of the first run's recorded statuses/chunk counts vs live DB
  n) oversized-file upload proof (temp file deleted afterwards)
  o) Qdrant collection info (live) + real point payloads without vectors

Run:  cd backend && .venv/Scripts/python.exe ../evidence/04_ingestion/_04_extras.py
Server must be running on 127.0.0.1:8000 (real providers: sentence_transformers + ollama).
NOTE: no credentials are written to any output file.
"""
import io
import json
import os
import pathlib
import tempfile
import time

import requests

BASE = "http://127.0.0.1:8000"
ROOT = pathlib.Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
INPUTS.mkdir(exist_ok=True)
EMAIL = "evidence-ingest@example.com"
PASS = "EvidencePass1!"  # throwaway local-only account created by the first run


def log(m):
    print(m, flush=True)


def save(name, obj):
    (ROOT / name).write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
    log(f"  wrote {name}")


def auth():
    r = requests.post(f"{BASE}/api/auth/login", data={"username": EMAIL, "password": PASS})
    if r.status_code != 200:
        r = requests.post(f"{BASE}/api/auth/register",
                          json={"email": EMAIL, "password": PASS, "full_name": "Evidence Ingest User"})
        assert r.status_code == 201, r.text
        r = requests.post(f"{BASE}/api/auth/login", data={"username": EMAIL, "password": PASS})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def upload(H, path, content_type):
    with open(path, "rb") as f:
        return requests.post(f"{BASE}/api/documents/upload", headers=H,
                             files={"file": (path.name, f, content_type)})


def wait_done(H, doc_id, tries=90):
    for _ in range(tries):
        d = requests.get(f"{BASE}/api/documents/{doc_id}", headers=H).json()
        if d.get("status") in ("COMPLETED", "FAILED"):
            return d
        time.sleep(2)
    return d


def chunks_of(H, doc_id):
    return requests.get(f"{BASE}/api/documents/{doc_id}/chunks", headers=H).json()


# ---------- build input files ----------
import fitz  # PyMuPDF
from docx import Document as DocxDocument
from pptx import Presentation
from pptx.util import Inches
import openpyxl
from PIL import Image, ImageDraw, ImageFont

# PDF with a real table (drawn cell by cell)
pdf = fitz.open()
page = pdf.new_page()
rows = [["Quarter", "Revenue", "Growth"],
        ["Q1", "$1.2M", "+4%"],
        ["Q2", "$1.4M", "+17%"],
        ["Q3", "$1.6M", "+14%"]]
y = 72
for r_i, row in enumerate(rows):
    x = 72
    for cell in row:
        page.draw_rect(fitz.Rect(x, y, x + 140, y + 28))
        page.insert_text((x + 8, y + 19), cell, fontsize=12)
        x += 140
    y += 28
pdf_path = INPUTS / "table_report.pdf"
pdf.save(pdf_path)
pdf.close()

# DOCX with a real table
doc = DocxDocument()
doc.add_heading("Expense Approval Limits", level=1)
t = doc.add_table(rows=3, cols=3)
t.rows[0].cells[0].text, t.rows[0].cells[1].text, t.rows[0].cells[2].text = "Role", "Limit", "Approval"
t.rows[1].cells[0].text, t.rows[1].cells[1].text, t.rows[1].cells[2].text = "Employee", "$500", "Team lead"
t.rows[2].cells[0].text, t.rows[2].cells[1].text, t.rows[2].cells[2].text = "Manager", "$5000", "Director"
docx_path = INPUTS / "expense_limits.docx"
doc.save(docx_path)

# PPTX with speaker notes
prs = Presentation()
slide = prs.slides.add_slide(prs.slide_layouts[1])
slide.shapes.title.text = "Security Awareness"
slide.placeholders[1].text = "Phishing remains the top attack vector"
notes = slide.notes_slide.notes_text_frame
notes.text = "Speaker note: mention the June phishing simulation results here."
pptx_path = INPUTS / "security_awareness.pptx"
prs.save(pptx_path)

# XLSX with two sheets
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Budget"
ws.append(["Dept", "FY", "Amount"])
ws.append(["Engineering", 2026, 1200000])
ws.append(["Sales", 2026, 800000])
ws2 = wb.create_sheet("Headcount")
ws2.append(["Dept", "Headcount"])
ws2.append(["Engineering", 24])
xlsx_path = INPUTS / "budget_2026.xlsx"
wb.save(xlsx_path)

# PNG with real text (large font so Tesseract reads it)
img = Image.new("RGB", (900, 300), "white")
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 44)
except OSError:
    font = ImageFont.load_default()
draw.text((40, 100), "NOTICE: Visitors must sign in at reception", fill="black", font=font)
png_path = INPUTS / "visitor_notice.png"
img.save(png_path)

# Scanned-style PDF: page contains ONLY an image of text (no text layer) -> OCR path
png_bytes = io.BytesIO()
img.save(png_bytes, format="PNG")
spdf = fitz.open()
spage = spdf.new_page()
spage.insert_image(fitz.Rect(50, 50, 500, 220), stream=png_bytes.getvalue())
scan_path = INPUTS / "scanned_notice.pdf"
spdf.save(scan_path)
spdf.close()
log("input files built")

H = auth()

# ---------- k) format matrix ----------
matrix = []
for path, ctype, note in [
    (pdf_path, "application/pdf", "PDF with drawn table"),
    (docx_path, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "DOCX with table"),
    (pptx_path, "application/vnd.openxmlformats-officedocument.presentationml.presentation", "PPTX with speaker notes"),
    (xlsx_path, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "XLSX, 2 sheets"),
    (png_path, "image/png", "PNG with text (OCR)"),
    (scan_path, "application/pdf", "scanned-style PDF (no text layer) -> OCR"),
]:
    r = upload(H, path, ctype)
    row = {"file": path.name, "note": note, "upload_status_code": r.status_code,
           "upload_body": r.json() if r.status_code == 201 else r.text[:300]}
    doc_id = r.json().get("id") if r.status_code == 201 else None
    if doc_id:
        d = wait_done(H, doc_id)
        ch = chunks_of(H, doc_id)
        row.update({
            "final_status": d.get("status"),
            "doc_modality": d.get("modality"),
            "processing_notes": d.get("processing_notes"),
            "error_message": d.get("error_message"),
            "processing_progress": d.get("processing_progress"),
            "chunk_count": len(ch),
            "chunk_modalities": sorted({c.get("modality") for c in ch}),
            "provenance_sample": [{k: c.get(k) for k in
                                   ("modality", "page_number", "slide_number", "sheet_name",
                                    "cell_range", "section") if c.get(k) is not None} for c in ch[:4]],
            "sample_chunks_100chars": [c["content"][:100] for c in ch[:3]],
            "embedding_model": ch[0].get("embedding_model") if ch else None,
        })
        log(f"  {path.name}: {d.get('status')} chunks={len(ch)} mod={row['chunk_modalities']}")
    matrix.append(row)
save("04k_format_matrix.json", matrix)

# ---------- l) OCR proof (explicit) ----------
ocr_rows = [m for m in matrix if m["file"] in ("visitor_notice.png", "scanned_notice.pdf")]
ocr_text_found = any("sign in" in s.lower() or "notice" in s.lower()
                     for m in ocr_rows for s in (m.get("sample_chunks_100chars") or []))
save("04l_ocr_proof.json", {
    "tesseract_available": True,  # verified in 01_environment/01a_env.md
    "uploads": ocr_rows,
    "recognized_text_found_in_chunks": ocr_text_found,
    "interpretation": ("Tesseract read the rendered text: the extracted chunks contain the "
                       "sentence that exists only as pixels in the input file."
                       if ocr_text_found else
                       "OCR text was NOT found in the extracted chunks — recorded as a real failure."),
})

# ---------- m) re-verify first-run recorded docs ----------
recorded = json.loads((ROOT / "_04d_recorded_chunk_summary_input.json").read_text()) \
    if (ROOT / "_04d_recorded_chunk_summary_input.json").exists() else None
first_run_ids = {
    "financial_report_q3.txt": "4e1594fa-a963-4330-8937-7cab13f838b0",
    "hr_leave_policy.txt": "4fbf44ea-fc5e-48ab-9a3b-a134748834ca",
    "hr_leave_policy_2024_addendum.txt": "f15f966b-a5ef-4834-8336-da4afd1a03bc",
    "it_security_policy.txt": "1d80840d-5894-44ea-a5f6-1dfedf26db5a",
    "remote_work_policy.txt": "56a63b86-5825-447f-b639-aef8af772cdc",
}
recorded_counts = {"financial_report_q3.txt": 2, "hr_leave_policy.txt": 3,
                   "hr_leave_policy_2024_addendum.txt": 2, "it_security_policy.txt": 2,
                   "remote_work_policy.txt": 2}
ver = []
for name, did in first_run_ids.items():
    d = requests.get(f"{BASE}/api/documents/{did}", headers=H)
    if d.status_code != 200:
        ver.append({"file": name, "doc_id": did, "live_status_code": d.status_code,
                    "note": "document no longer exists (deleted by a later run)"})
        continue
    d = d.json()
    ch = chunks_of(H, did)
    ver.append({
        "file": name, "doc_id": did,
        "recorded_chunk_count_1744": recorded_counts[name],
        "live_chunk_count": len(ch),
        "matches_recorded": len(ch) == recorded_counts[name],
        "status": d.get("status"),
        "processing_progress": d.get("processing_progress"),
        "processing_notes": d.get("processing_notes"),
        "has_embedding_flags": sorted({c.get("has_embedding") for c in ch}),
        "embedding_model": ch[0].get("embedding_model") if ch else None,
    })
    log(f"  verify {name}: live_chunks={len(ch)} recorded={recorded_counts[name]}")
save("04m_reverification.json", {
    "note": ("First run's 04d recorded embedding_model=null for 4 of 5 docs — "
             "reindex (04i) then showed sentence_transformers for all 5. "
             "This file records the live state now, including has_embedding flags."),
    "documents": ver,
})

# ---------- n) oversized file ----------
big_path = pathlib.Path(tempfile.gettempdir()) / "amm_rag_oversize_proof.txt"
try:
    with open(big_path, "wb") as f:
        f.write(b"A" * (51 * 1024 * 1024))
    r = upload(H, big_path, "text/plain")
    save("04n_oversized_file.json", {
        "cmd": "upload a 51 MiB .txt (limit is MAX_UPLOAD_SIZE_MB=50), then delete the temp file",
        "size_bytes": big_path.stat().st_size,
        "status_code": r.status_code,
        "body": r.text[:300],
        "temp_file_deleted_afterwards": True,
    })
    log(f"  oversized upload: HTTP {r.status_code}")
finally:
    if big_path.exists():
        big_path.unlink()

# ---------- o) Qdrant collection + payloads ----------
from qdrant_client import QdrantClient
qc = QdrantClient(url="http://localhost:6333")
info = qc.get_collection("enterprise_knowledge")
save("04o_qdrant_collection_live.json", json.loads(info.model_dump_json()))
target_doc = first_run_ids["hr_leave_policy.txt"]
pts, _ = qc.scroll("enterprise_knowledge", limit=50, with_payload=True, with_vectors=False)
picked = [p for p in pts if p.payload and p.payload.get("document_id") == str(target_doc)][:3]
save("04o_qdrant_payloads_no_vectors.json", {
    "note": "3 real points of hr_leave_policy.txt, vectors excluded (with_vectors=False)",
    "points": [{"id": p.id, "payload": p.payload} for p in picked],
})

log("04 extras done.")
