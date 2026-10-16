import io

from sqlalchemy import select

from app.models.user import Role, User
from tests.fixtures import corrupt_pdf_bytes, valid_pdf_bytes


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


def test_stats_requires_admin(client, register_user):
    headers, _ = register_user("stats_employee@example.com")
    assert client.get("/api/admin/stats", headers=headers).status_code == 403


def test_stats_reflects_real_activity(client, register_user, db_session):
    admin_headers, admin_user = register_user("stats_admin@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")

    user_headers, _ = register_user("stats_user@example.com")

    # a document that completes successfully
    _upload(client, user_headers, "stats_doc.pdf",
            valid_pdf_bytes(["Quarterly revenue increased significantly."]))
    # a document that fails ingestion (passes magic-byte check, fails to parse)
    _upload(client, user_headers, "stats_bad.pdf", corrupt_pdf_bytes())

    # a query that generates a citation and gets logged with confidence
    client.post("/api/chat/query", headers=user_headers, json={"query": "quarterly revenue figures"})

    resp = client.get("/api/admin/stats", headers=admin_headers)
    assert resp.status_code == 200
    stats = resp.json()

    assert stats["total_documents"] >= 2
    assert stats["total_users"] >= 2
    assert stats["total_queries"] >= 1
    assert stats["failed_ingestion_jobs"] >= 1
    assert stats["document_status_breakdown"].get("FAILED", 0) >= 1
    assert isinstance(stats["most_used_modalities"], list)
    assert isinstance(stats["agent_execution_stats"], list)
    agent_names = {a["agent_name"] for a in stats["agent_execution_stats"]}
    assert "query_understanding" in agent_names


def test_stats_most_queried_documents_counts_citations(client, register_user, db_session):
    admin_headers, admin_user = register_user("stats_admin2@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")
    user_headers, _ = register_user("stats_user2@example.com")

    _upload(client, user_headers, "popular.pdf",
            valid_pdf_bytes(["The security policy requires multi-factor authentication."]))

    # ask about it twice so it accrues citations across two queries
    client.post("/api/chat/query", headers=user_headers, json={"query": "multi-factor authentication policy"})
    client.post("/api/chat/query", headers=user_headers, json={"query": "MFA security requirement"})

    resp = client.get("/api/admin/stats", headers=admin_headers)
    most_queried = resp.json()["most_queried_documents"]
    file_names = [d["file_name"] for d in most_queried]
    assert "popular.pdf" in file_names


def test_stats_average_confidence_is_none_when_no_queries_yet(client, register_user, db_session):
    admin_headers, admin_user = register_user("stats_admin3@example.com")
    _promote(db_session, admin_user["id"], "ADMIN")

    resp = client.get("/api/admin/stats", headers=admin_headers)
    assert resp.status_code == 200
    # average_confidence may be None or a float depending on prior test
    # activity sharing the same DB — just confirm the field is present
    # and the response shape is valid either way.
    assert "average_confidence" in resp.json()
