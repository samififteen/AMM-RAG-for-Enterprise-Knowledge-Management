import io

from sqlalchemy import select

from app.models.user import Role, User
from tests.fixtures import plain_text_bytes, valid_ooxml_bytes, valid_pdf_bytes


def _upload(client, headers, filename, content, content_type="application/octet-stream"):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def test_upload_requires_auth(client):
    resp = _upload(client, {}, "policy.pdf", valid_pdf_bytes())
    assert resp.status_code == 401


def test_upload_valid_pdf_succeeds(client, register_user):
    headers, _ = register_user("upload1@example.com")
    resp = _upload(client, headers, "HR_Policy.pdf", valid_pdf_bytes(), "application/pdf")
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["file_name"] == "HR_Policy.pdf"
    assert body["file_type"] == "pdf"
    assert body["status"] == "UPLOADED"
    assert body["error_message"] is None


def test_upload_valid_docx_succeeds(client, register_user):
    headers, _ = register_user("upload2@example.com")
    resp = _upload(
        client, headers, "Handbook.docx", valid_ooxml_bytes(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "UPLOADED"


def test_upload_plain_text_succeeds_with_no_content_check(client, register_user):
    headers, _ = register_user("upload3@example.com")
    resp = _upload(client, headers, "notes.txt", plain_text_bytes(), "text/plain")
    assert resp.status_code == 201
    assert resp.json()["status"] == "UPLOADED"


def test_upload_rejects_disallowed_extension(client, register_user):
    headers, _ = register_user("upload4@example.com")
    resp = _upload(client, headers, "script.exe", b"MZ\x90\x00")
    assert resp.status_code == 400
    assert "extension" in resp.json()["detail"].lower()


def test_upload_content_mismatch_is_recorded_as_failed_not_rejected(client, register_user):
    """
    A .pdf extension on content that isn't really a PDF should still be
    accepted as an upload (the request itself is well-formed) but the
    Document row must be created with status=FAILED and an explanatory
    error_message — never silently treated as a good upload, and never
    a hard rejection that loses the record.
    """
    headers, _ = register_user("upload5@example.com")
    resp = _upload(client, headers, "fake.pdf", plain_text_bytes(), "application/pdf")
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "FAILED"
    assert "extension" in body["error_message"].lower() or "pdf" in body["error_message"].lower()


def test_upload_rejects_empty_file(client, register_user):
    headers, _ = register_user("upload6@example.com")
    resp = _upload(client, headers, "empty.txt", b"", "text/plain")
    assert resp.status_code == 400


def test_list_documents_only_shows_own_uploads_for_employee(client, register_user):
    headers_a, _ = register_user("owner_a@example.com")
    headers_b, _ = register_user("owner_b@example.com")

    _upload(client, headers_a, "a.pdf", valid_pdf_bytes(), "application/pdf")
    _upload(client, headers_b, "b.pdf", valid_pdf_bytes(), "application/pdf")

    resp_a = client.get("/api/documents", headers=headers_a)
    assert resp_a.status_code == 200
    file_names_a = {d["file_name"] for d in resp_a.json()}
    assert "a.pdf" in file_names_a
    assert "b.pdf" not in file_names_a


def test_admin_sees_all_documents(client, register_user, db_session):
    headers_employee, employee_user = register_user("emp_for_admin_test@example.com")
    _upload(client, headers_employee, "employee_doc.pdf", valid_pdf_bytes(), "application/pdf")

    headers_admin, admin_user = register_user("admin_for_test@example.com")
    # Promote to ADMIN directly in the DB — there is no self-service or
    # admin-promotion endpoint yet (that's Phase 12); this is the test
    # simulating what an already-existing admin would do.
    admin_role = db_session.scalar(select(Role).where(Role.name == "ADMIN"))
    user_row = db_session.get(User, admin_user["id"])
    user_row.role_id = admin_role.id
    db_session.commit()

    resp = client.get("/api/documents", headers=headers_admin)
    assert resp.status_code == 200
    file_names = {d["file_name"] for d in resp.json()}
    assert "employee_doc.pdf" in file_names


def test_get_document_not_found_for_other_users(client, register_user):
    headers_a, _ = register_user("get_owner@example.com")
    headers_b, _ = register_user("get_stranger@example.com")

    upload_resp = _upload(client, headers_a, "private.pdf", valid_pdf_bytes(), "application/pdf")
    doc_id = upload_resp.json()["id"]

    own_view = client.get(f"/api/documents/{doc_id}", headers=headers_a)
    assert own_view.status_code == 200

    other_view = client.get(f"/api/documents/{doc_id}", headers=headers_b)
    assert other_view.status_code == 404


def test_delete_document_requires_ownership(client, register_user):
    headers_a, _ = register_user("delete_owner@example.com")
    headers_b, _ = register_user("delete_stranger@example.com")

    upload_resp = _upload(client, headers_a, "to_delete.pdf", valid_pdf_bytes(), "application/pdf")
    doc_id = upload_resp.json()["id"]

    forbidden = client.delete(f"/api/documents/{doc_id}", headers=headers_b)
    assert forbidden.status_code == 404  # not visible to a stranger at all

    allowed = client.delete(f"/api/documents/{doc_id}", headers=headers_a)
    assert allowed.status_code == 204

    gone = client.get(f"/api/documents/{doc_id}", headers=headers_a)
    assert gone.status_code == 404


def test_reindex_requires_ownership(client, register_user):
    headers_a, _ = register_user("reindex_owner@example.com")
    headers_b, _ = register_user("reindex_stranger@example.com")

    upload_resp = _upload(client, headers_a, "reindex_me.pdf", valid_pdf_bytes(), "application/pdf")
    doc_id = upload_resp.json()["id"]

    forbidden = client.post(f"/api/documents/{doc_id}/reindex", headers=headers_b)
    assert forbidden.status_code == 404  # not visible to a stranger at all

    allowed = client.post(f"/api/documents/{doc_id}/reindex", headers=headers_a)
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "PROCESSING"


# ---- processing progress (the documents UI's stage-by-stage bar) ----

def test_upload_response_seeds_a_queued_stage(client, register_user):
    headers, _ = register_user("progress_seed@example.com")
    resp = _upload(client, headers, "queued.pdf", valid_pdf_bytes(), "application/pdf")
    assert resp.status_code == 201
    body = resp.json()
    # Serialized before the background task runs, so the very first poll
    # must already have a label to render instead of an empty bar.
    assert body["status"] == "UPLOADED"
    assert body["processing_stage"] == "Queued for processing"
    assert body["processing_progress"] == 0


def test_background_processing_reaches_100_with_a_final_stage(client, register_user, db_session):
    import uuid as uuid_mod

    from app.models.document import Document

    headers, _ = register_user("progress_done@example.com")
    content = valid_pdf_bytes(["Employees get twenty five days of annual leave."])
    resp = _upload(client, headers, "done.pdf", content, "application/pdf")
    doc_id = resp.json()["id"]

    # TestClient runs the background task to completion before returning
    # (same pattern test_extraction.py's _refresh relies on).
    db_session.expire_all()
    document = db_session.get(Document, uuid_mod.UUID(doc_id))
    assert document.status == "COMPLETED"
    assert document.processing_progress == 100
    assert document.processing_stage == "Completed"


def test_reindex_resets_progress_then_completes_again(client, register_user):
    headers, _ = register_user("progress_reindex@example.com")
    content = valid_pdf_bytes(["Annual leave is twenty five days."])
    upload_resp = _upload(client, headers, "again.pdf", content, "application/pdf")
    doc_id = upload_resp.json()["id"]
    # first run finished — the card would show a full bar and "Ready"
    assert client.get(f"/api/documents/{doc_id}", headers=headers).json()["processing_progress"] == 100

    reindexed = client.post(f"/api/documents/{doc_id}/reindex", headers=headers)
    assert reindexed.status_code == 200
    # the new run starts over: the route rewinds the bar before the
    # background task takes it forward again (progress is monotonic
    # within a run, so the reset has to happen here)
    body = reindexed.json()
    assert body["processing_progress"] == 0
    assert body["processing_stage"] == "Queued for processing"

    after = client.get(f"/api/documents/{doc_id}", headers=headers).json()
    assert after["status"] == "COMPLETED"
    assert after["processing_progress"] == 100
