import io

from sqlalchemy import select

from app.models.user import Role, User
from tests.fixtures import valid_pdf_bytes


def _upload(client, headers, filename, content, content_type="application/pdf"):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def _promote(db_session, user_id: str, role_name: str):
    role = db_session.scalar(select(Role).where(Role.name == role_name))
    user_row = db_session.get(User, user_id)
    user_row.role_id = role.id
    db_session.commit()


def test_granting_permission_requires_admin(client, register_user):
    headers_owner, _ = register_user("perm_owner_noadmin@example.com")
    resp = _upload(client, headers_owner, "doc.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    forbidden = client.post(
        f"/api/documents/{doc_id}/permissions", headers=headers_owner, json={"role": "HR"}
    )
    assert forbidden.status_code == 403


def test_stranger_cannot_see_document_before_grant(client, register_user):
    headers_owner, _ = register_user("perm_owner_a@example.com")
    headers_hr, _ = register_user("perm_hr_before@example.com")

    resp = _upload(client, headers_owner, "confidential.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    forbidden = client.get(f"/api/documents/{doc_id}", headers=headers_hr)
    assert forbidden.status_code == 404


def test_grant_makes_document_visible_to_the_granted_role(client, register_user, db_session):
    admin_headers, admin_user = register_user("perm_admin_a@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")

    owner_headers, _ = register_user("perm_owner_b@example.com")
    hr_headers, hr_user = register_user("perm_hr_after@example.com")
    _promote(db_session, hr_user["id"], "HR")

    resp = _upload(client, owner_headers, "hr_visible.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    # not visible to HR yet
    assert client.get(f"/api/documents/{doc_id}", headers=hr_headers).status_code == 404

    grant_resp = client.post(
        f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "HR"}
    )
    assert grant_resp.status_code == 201
    assert grant_resp.json()["role"] == "HR"

    # now visible
    visible = client.get(f"/api/documents/{doc_id}", headers=hr_headers)
    assert visible.status_code == 200

    # and shows up in HR's document list too
    listing = client.get("/api/documents", headers=hr_headers)
    file_names = {d["file_name"] for d in listing.json()}
    assert "hr_visible.pdf" in file_names


def test_revoke_removes_visibility_again(client, register_user, db_session):
    admin_headers, admin_user = register_user("perm_admin_b@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")

    owner_headers, _ = register_user("perm_owner_c@example.com")
    finance_headers, finance_user = register_user("perm_finance@example.com")
    _promote(db_session, finance_user["id"], "FINANCE")

    resp = _upload(client, owner_headers, "finance_doc.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    grant = client.post(
        f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "FINANCE"}
    ).json()
    assert client.get(f"/api/documents/{doc_id}", headers=finance_headers).status_code == 200

    revoke_resp = client.delete(
        f"/api/documents/{doc_id}/permissions/{grant['id']}", headers=admin_headers
    )
    assert revoke_resp.status_code == 204

    assert client.get(f"/api/documents/{doc_id}", headers=finance_headers).status_code == 404


def test_grant_makes_chunks_searchable_by_the_granted_role(client, register_user, db_session):
    """
    The end-to-end proof this feature actually works: granting a role
    access to a document must make its *content* searchable by that
    role via /api/search — not just visible as a document listing —
    which requires the Qdrant payload sync (sync_chunk_allowed_roles)
    to have actually happened, not just the Postgres row.
    """
    admin_headers, admin_user = register_user("perm_admin_c@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")

    owner_headers, _ = register_user("perm_owner_d@example.com")
    hr_headers, hr_user = register_user("perm_hr_search@example.com")
    _promote(db_session, hr_user["id"], "HR")

    resp = _upload(
        client, owner_headers, "hr_policy_grant.pdf",
        valid_pdf_bytes(["The remote work stipend is five hundred dollars per month."]),
    )
    doc_id = resp.json()["id"]

    # HR can't find it yet
    before = client.post("/api/search", headers=hr_headers, json={"query": "remote work stipend amount"})
    assert doc_id not in {r["document_id"] for r in before.json()}

    client.post(f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "HR"})

    after = client.post("/api/search", headers=hr_headers, json={"query": "remote work stipend amount"})
    assert doc_id in {r["document_id"] for r in after.json()}


def test_list_permissions_shows_current_grants(client, register_user, db_session):
    admin_headers, admin_user = register_user("perm_admin_d@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")
    owner_headers, _ = register_user("perm_owner_e@example.com")

    resp = _upload(client, owner_headers, "multi_grant.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    client.post(f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "HR"})
    client.post(f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "FINANCE"})

    listing = client.get(f"/api/documents/{doc_id}/permissions", headers=owner_headers)
    assert listing.status_code == 200
    roles = {p["role"] for p in listing.json()}
    assert roles == {"HR", "FINANCE"}


def test_granting_unknown_role_returns_400(client, register_user, db_session):
    admin_headers, admin_user = register_user("perm_admin_e@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")
    owner_headers, _ = register_user("perm_owner_f@example.com")

    resp = _upload(client, owner_headers, "doc2.pdf", valid_pdf_bytes())
    doc_id = resp.json()["id"]

    bad = client.post(
        f"/api/documents/{doc_id}/permissions", headers=admin_headers, json={"role": "NOT_A_ROLE"}
    )
    assert bad.status_code == 400
