from sqlalchemy import select

from app.models.user import Role, User


def _promote_to_admin(db_session, user_id: str):
    admin_role = db_session.scalar(select(Role).where(Role.name == "ADMIN"))
    user_row = db_session.get(User, user_id)
    user_row.role_id = admin_role.id
    db_session.commit()


def test_admin_endpoints_require_admin_role(client, register_user):
    headers, _ = register_user("admin_test_employee@example.com")
    assert client.get("/api/admin/users", headers=headers).status_code == 403
    assert client.get("/api/admin/roles", headers=headers).status_code == 403
    assert client.patch(
        "/api/admin/users/00000000-0000-0000-0000-000000000000/role",
        headers=headers, json={"role": "HR"},
    ).status_code == 403


def test_admin_endpoints_require_auth(client):
    assert client.get("/api/admin/users").status_code == 401


def test_admin_can_list_all_users(client, register_user, db_session):
    headers_a, user_a = register_user("admin_list_a@example.com")
    headers_b, user_b = register_user("admin_list_b@example.com")
    _promote_to_admin(db_session, user_a["id"])

    resp = client.get("/api/admin/users", headers=headers_a)
    assert resp.status_code == 200
    emails = {u["email"] for u in resp.json()}
    assert "admin_list_a@example.com" in emails
    assert "admin_list_b@example.com" in emails


def test_admin_can_list_roles(client, register_user, db_session):
    headers, user = register_user("admin_roles@example.com")
    _promote_to_admin(db_session, user["id"])

    resp = client.get("/api/admin/roles", headers=headers)
    assert resp.status_code == 200
    names = {r["name"] for r in resp.json()}
    assert names == {"ADMIN", "MANAGER", "EMPLOYEE", "HR", "FINANCE", "VIEWER"}


def test_admin_can_change_a_users_role(client, register_user, db_session):
    admin_headers, admin_user = register_user("admin_changer@example.com")
    _promote_to_admin(db_session, admin_user["id"])

    _, target_user = register_user("admin_target@example.com")
    assert target_user["role"]["name"] == "EMPLOYEE"

    resp = client.patch(
        f"/api/admin/users/{target_user['id']}/role",
        headers=admin_headers, json={"role": "HR"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"]["name"] == "HR"


def test_admin_role_change_rejects_unknown_role(client, register_user, db_session):
    admin_headers, admin_user = register_user("admin_bad_role@example.com")
    _promote_to_admin(db_session, admin_user["id"])
    _, target_user = register_user("admin_bad_role_target@example.com")

    resp = client.patch(
        f"/api/admin/users/{target_user['id']}/role",
        headers=admin_headers, json={"role": "SUPERUSER"},
    )
    assert resp.status_code == 400


def test_admin_role_change_rejects_unknown_user(client, register_user, db_session):
    admin_headers, admin_user = register_user("admin_bad_user@example.com")
    _promote_to_admin(db_session, admin_user["id"])

    resp = client.patch(
        "/api/admin/users/00000000-0000-0000-0000-000000000000/role",
        headers=admin_headers, json={"role": "HR"},
    )
    assert resp.status_code == 404
