def test_register_creates_user_with_default_employee_role(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "supersecret1",
            "full_name": "Alice",
            "department": "Ops",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["role"]["name"] == "EMPLOYEE"
    assert "access_token" in body
    # the password must never come back in the response
    assert "password" not in body["user"]
    assert "hashed_password" not in body["user"]


def test_register_duplicate_email_returns_409(client):
    payload = {
        "email": "bob@example.com",
        "password": "supersecret1",
        "full_name": "Bob",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


def test_register_cannot_self_assign_a_role(client):
    # UserRegister has no `role` field at all — this proves elevation
    # isn't possible even if a client tries to smuggle one in.
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "carol@example.com",
            "password": "supersecret1",
            "full_name": "Carol",
            "role": "ADMIN",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"]["name"] == "EMPLOYEE"


def test_login_with_correct_credentials_returns_token(client):
    client.post(
        "/api/auth/register",
        json={"email": "dave@example.com", "password": "correcthorse1", "full_name": "Dave"},
    )
    resp = client.post(
        "/api/auth/login",
        data={"username": "dave@example.com", "password": "correcthorse1"},
    )
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"


def test_login_with_wrong_password_returns_401(client):
    client.post(
        "/api/auth/register",
        json={"email": "erin@example.com", "password": "correcthorse1", "full_name": "Erin"},
    )
    resp = client.post(
        "/api/auth/login",
        data={"username": "erin@example.com", "password": "wrongpassword"},
    )
    assert resp.status_code == 401


def test_login_with_unknown_email_returns_401(client):
    resp = client.post(
        "/api/auth/login",
        data={"username": "nobody@example.com", "password": "whatever1"},
    )
    assert resp.status_code == 401


def test_me_requires_a_valid_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user_for_valid_token(client):
    register_resp = client.post(
        "/api/auth/register",
        json={"email": "frank@example.com", "password": "correcthorse1", "full_name": "Frank"},
    )
    token = register_resp.json()["access_token"]

    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "frank@example.com"


def test_me_rejects_a_garbage_token(client):
    resp = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_logout_requires_auth_and_returns_message(client):
    register_resp = client.post(
        "/api/auth/register",
        json={"email": "grace@example.com", "password": "correcthorse1", "full_name": "Grace"},
    )
    token = register_resp.json()["access_token"]

    resp = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert "message" in resp.json()

    unauthenticated = client.post("/api/auth/logout")
    assert unauthenticated.status_code == 401


def test_passwords_are_hashed_not_stored_in_plaintext(client, db_session):
    from app.services.auth_service import get_user_by_email

    client.post(
        "/api/auth/register",
        json={"email": "henry@example.com", "password": "correcthorse1", "full_name": "Henry"},
    )
    user = get_user_by_email(db_session, "henry@example.com")
    assert user is not None
    assert user.hashed_password != "correcthorse1"
    assert user.hashed_password.startswith("$2b$")
