import io

from tests.fixtures import valid_pdf_bytes


def _upload(client, headers, filename, content, content_type="application/pdf"):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def test_search_requires_auth(client):
    resp = client.post("/api/search", json={"query": "leave policy"})
    assert resp.status_code == 401


def test_search_finds_uploaded_content(client, register_user):
    headers, _ = register_user("search_basic@example.com")
    _upload(client, headers, "leave.pdf", valid_pdf_bytes(["Employees get twenty days of annual leave."]))

    resp = client.post("/api/search", headers=headers, json={"query": "annual leave", "top_k": 3})
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) >= 1
    assert results[0]["file_name"] == "leave.pdf"
    assert "score" in results[0]


def test_search_never_returns_another_users_documents(client, register_user):
    """
    The critical authorization property, exercised through the real HTTP
    API this time (test_vector_store.py already proves it at the Qdrant
    layer directly): user B must never see user A's content in search
    results, even when A's content is a far better semantic match for
    B's query than anything B owns.
    """
    headers_a, _ = register_user("search_owner_a@example.com")
    headers_b, _ = register_user("search_owner_b@example.com")

    _upload(client, headers_a, "confidential_a.pdf",
            valid_pdf_bytes(["The secret merger price is four hundred million dollars."]))
    _upload(client, headers_b, "b_own_doc.pdf",
            valid_pdf_bytes(["The office coffee machine is on the third floor."]))

    resp = client.post("/api/search", headers=headers_b,
                        json={"query": "merger price acquisition", "top_k": 5})
    assert resp.status_code == 200
    results = resp.json()
    file_names = {r["file_name"] for r in results}
    assert "confidential_a.pdf" not in file_names


def test_admin_search_can_see_all_users_documents(client, register_user, db_session):
    from sqlalchemy import select
    from app.models.user import Role, User

    headers_employee, employee_user = register_user("search_emp_for_admin@example.com")
    _upload(client, headers_employee, "employee_search_doc.pdf",
            valid_pdf_bytes(["Quarterly revenue increased significantly this year."]))

    headers_admin, admin_user = register_user("search_admin@example.com")
    admin_role = db_session.scalar(select(Role).where(Role.name == "ADMIN"))
    user_row = db_session.get(User, admin_user["id"])
    user_row.role_id = admin_role.id
    db_session.commit()

    resp = client.post("/api/search", headers=headers_admin,
                        json={"query": "quarterly revenue", "top_k": 5})
    assert resp.status_code == 200
    file_names = {r["file_name"] for r in resp.json()}
    assert "employee_search_doc.pdf" in file_names


def test_search_validates_top_k_bounds(client, register_user):
    headers, _ = register_user("search_bounds@example.com")
    resp = client.post("/api/search", headers=headers, json={"query": "test", "top_k": 100})
    assert resp.status_code == 422
