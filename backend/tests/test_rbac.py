import uuid

import pytest
from fastapi import HTTPException

from app.api.deps import require_role
from app.models.user import Role, User


def _fake_user(role_name: str) -> User:
    user = User(
        id=uuid.uuid4(),
        email="x@example.com",
        hashed_password="irrelevant",
        full_name="X",
        role_id=uuid.uuid4(),
        is_active=True,
    )
    # role is normally loaded via the relationship; set it directly here
    # since this is a pure in-memory unit test with no DB session.
    user.role = Role(id=uuid.uuid4(), name=role_name)
    return user


def test_require_role_allows_matching_role():
    dependency = require_role("ADMIN", "HR")
    user = _fake_user("HR")
    assert dependency(current_user=user) is user


def test_require_role_rejects_non_matching_role():
    dependency = require_role("ADMIN", "HR")
    user = _fake_user("EMPLOYEE")
    with pytest.raises(HTTPException) as exc_info:
        dependency(current_user=user)
    assert exc_info.value.status_code == 403


def test_require_role_with_single_role():
    dependency = require_role("FINANCE")
    assert dependency(current_user=_fake_user("FINANCE")) is not None
    with pytest.raises(HTTPException):
        dependency(current_user=_fake_user("VIEWER"))
