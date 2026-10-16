import io

from app.models.document import Document
from tests.fixtures import (
    corrupt_pdf_bytes,
    plain_text_bytes,
    scanned_pdf_bytes,
    valid_docx_bytes,
    valid_image_with_text_bytes,
    valid_pdf_bytes,
    valid_pptx_bytes,
    valid_xlsx_bytes,
)


def _upload(client, headers, filename, content, content_type):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def _refresh(db_session, document_id):
    """Force the shared test session to see committed changes made by the
    background task's separate session (see conftest.py)."""
    db_session.expire_all()
    return db_session.get(Document, document_id)


def test_pdf_extraction_produces_page_level_chunks(client, register_user, db_session):
    headers, _ = register_user("pdf_extract@example.com")
    content = valid_pdf_bytes(["First page of the policy document.", "Second page with more detail."])
    resp = _upload(client, headers, "policy.pdf", content, "application/pdf")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"
    assert document.modality == "text"

    chunks_resp = client.get(f"/api/documents/{doc_id}/chunks", headers=headers)
    assert chunks_resp.status_code == 200
    chunks = chunks_resp.json()
    assert len(chunks) == 2
    assert {c["page_number"] for c in chunks} == {1, 2}
    assert "First page" in chunks[0]["content"] or "First page" in chunks[1]["content"]
    assert all(c["modality"] == "text" for c in chunks)


def test_scanned_pdf_falls_back_to_ocr(client, register_user, db_session):
    headers, _ = register_user("scanned_pdf@example.com")
    resp = _upload(client, headers, "scan.pdf", scanned_pdf_bytes(), "application/pdf")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"
    assert document.modality == "scanned_document"
    assert document.processing_notes is not None
    assert "OCR" in document.processing_notes

    chunks_resp = client.get(f"/api/documents/{doc_id}/chunks", headers=headers)
    chunks = chunks_resp.json()
    assert len(chunks) == 1
    assert chunks[0]["modality"] == "scanned_document"
    # OCR on a large, high-contrast rendered heading should read reliably.
    assert "SCANNED" in chunks[0]["content"].upper()


def test_corrupt_pdf_marks_document_failed(client, register_user, db_session):
    headers, _ = register_user("corrupt_pdf@example.com")
    resp = _upload(client, headers, "corrupt.pdf", corrupt_pdf_bytes(), "application/pdf")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "FAILED"
    assert document.error_message is not None


def test_docx_extraction_tracks_headings_and_tables(client, register_user, db_session):
    headers, _ = register_user("docx_extract@example.com")
    resp = _upload(client, headers, "Handbook.docx", valid_docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    sections = {c["section"] for c in chunks if c["section"]}
    assert "Leave Policy" in sections
    assert "Approval Process" in sections

    table_chunks = [c for c in chunks if c["modality"] == "table"]
    assert len(table_chunks) == 1
    assert "Annual" in table_chunks[0]["content"]


def test_pptx_extraction_tracks_slide_and_notes(client, register_user, db_session):
    headers, _ = register_user("pptx_extract@example.com")
    resp = _upload(client, headers, "Q3.pptx", valid_pptx_bytes(),
                    "application/vnd.openxmlformats-officedocument.presentationml.presentation")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"
    assert document.modality == "presentation"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert all(c["slide_number"] == 1 for c in chunks)

    slide_chunk = next(c for c in chunks if c["modality"] == "presentation")
    assert "Q3 Revenue Summary" in slide_chunk["content"]

    notes_chunk = next(c for c in chunks if c["section"] == "Speaker Notes")
    assert "APAC" in notes_chunk["content"]


def test_xlsx_extraction_produces_sheet_level_chunk(client, register_user, db_session):
    headers, _ = register_user("xlsx_extract@example.com")
    resp = _upload(client, headers, "Revenue.xlsx", valid_xlsx_bytes(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"
    assert document.modality == "spreadsheet"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert len(chunks) == 1
    assert chunks[0]["sheet_name"] == "Revenue"
    assert "134000" in chunks[0]["content"]


def test_txt_extraction_splits_paragraphs(client, register_user, db_session):
    headers, _ = register_user("txt_extract@example.com")
    resp = _upload(client, headers, "notes.txt", plain_text_bytes(), "text/plain")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert len(chunks) == 3
    assert all(c["modality"] == "text" for c in chunks)


def test_image_extraction_via_ocr(client, register_user, db_session):
    headers, _ = register_user("image_extract@example.com")
    resp = _upload(client, headers, "invoice.png", valid_image_with_text_bytes("INVOICE 2026"), "image/png")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"
    assert document.modality == "image"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert len(chunks) == 1
    assert "INVOICE" in chunks[0]["content"].upper()


def test_chunks_endpoint_respects_document_visibility(client, register_user):
    headers_a, _ = register_user("chunks_owner@example.com")
    headers_b, _ = register_user("chunks_stranger@example.com")

    resp = _upload(client, headers_a, "private.pdf", valid_pdf_bytes(), "application/pdf")
    doc_id = resp.json()["id"]

    forbidden = client.get(f"/api/documents/{doc_id}/chunks", headers=headers_b)
    assert forbidden.status_code == 404


def test_reindex_reprocesses_and_produces_fresh_chunks(client, register_user, db_session):
    headers, _ = register_user("reindex_full_pipeline@example.com")
    resp = _upload(client, headers, "reindex_full.pdf", valid_pdf_bytes(["Original content."]), "application/pdf")
    doc_id = resp.json()["id"]

    original_chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    original_chunk_ids = {c["id"] for c in original_chunks}
    assert len(original_chunks) == 1

    reindex_resp = client.post(f"/api/documents/{doc_id}/reindex", headers=headers)
    assert reindex_resp.status_code == 200

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"

    new_chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    new_chunk_ids = {c["id"] for c in new_chunks}
    assert len(new_chunks) == 1
    # reprocessing should replace old chunks, not accumulate duplicates
    assert not (original_chunk_ids & new_chunk_ids)


def test_chunks_are_embedded_using_the_configured_provider(client, register_user):
    headers, _ = register_user("embed_check@example.com")
    resp = _upload(client, headers, "embed_me.pdf", valid_pdf_bytes(), "application/pdf")
    doc_id = resp.json()["id"]

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert len(chunks) >= 1
    for chunk in chunks:
        assert chunk["has_embedding"] is True
        # tests run against the offline fallback (see conftest.py) since
        # this sandbox has no network access to huggingface.co
        assert chunk["embedding_model"] == "local_hash:384"
    # the raw vector must never be serialized into the API response
    assert "embedding" not in chunks[0]


def test_oversized_extracted_unit_is_split_into_multiple_labeled_chunks(client, register_user, db_session):
    headers, _ = register_user("oversized_chunk@example.com")
    long_paragraph = " ".join(f"sentence{i}" for i in range(400))  # well over CHUNK_MAX_CHARS
    resp = _upload(client, headers, "long.txt", long_paragraph.encode(), "text/plain")
    doc_id = resp.json()["id"]

    document = _refresh(db_session, doc_id)
    assert document.status == "COMPLETED"

    chunks = client.get(f"/api/documents/{doc_id}/chunks", headers=headers).json()
    assert len(chunks) > 1
    assert all(c["has_embedding"] for c in chunks)
    assert all("part" in (c["section"] or "").lower() for c in chunks)
    # reassembling should roughly reconstruct the original content
    # (allowing for the deliberate word-level overlap between chunks)
    assert "sentence0" in chunks[0]["content"]
    assert "sentence399" in chunks[-1]["content"]
