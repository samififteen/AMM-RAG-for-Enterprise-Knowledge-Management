"""
Auth service layer — keeps app/api/auth.py thin and keeps DB/query logic
out of the route handlers, per the "keep authentication separate from
business logic" principle in the spec.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.enums import RoleName
from app.models.user import Role, User
from app.schemas.auth import UserRegister


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_role_by_name(db: Session, name: str) -> Role | None:
    return db.scalar(select(Role).where(Role.name == name))


class EmailAlreadyRegisteredError(Exception):
    pass


def register_user(db: Session, payload: UserRegister) -> User:
    if get_user_by_email(db, payload.email):
        raise EmailAlreadyRegisteredError(payload.email)

    # Self-registration is always EMPLOYEE. Elevating to HR/FINANCE/ADMIN/
    # MANAGER is an admin action (Phase 12), never something the payload
    # itself can request — this is what keeps RBAC meaningful.
    default_role = get_role_by_name(db, RoleName.EMPLOYEE.value)
    if default_role is None:
        raise RuntimeError(
            "EMPLOYEE role is not seeded. Run `alembic upgrade head` "
            "before starting the API."
        )

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        department=payload.department,
        role_id=default_role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
