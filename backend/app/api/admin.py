"""
GET   /api/admin/users
PATCH /api/admin/users/{id}/role
GET   /api/admin/roles
GET   /api/admin/stats

All routes require ADMIN — enforced by `require_role("ADMIN")`, the same
dependency used everywhere else in the app for server-side RBAC (never
frontend-hidden).
"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.database.session import get_db
from app.models.user import Role, User
from app.schemas.admin import AdminRoleRead, AdminStatsRead, AdminUserRead, RoleChangeRequest
from app.services import admin_service

router = APIRouter()


@router.get("/users", response_model=list[AdminUserRead])
def list_users(
    _admin: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> list[AdminUserRead]:
    return [AdminUserRead.from_user(u) for u in admin_service.list_all_users(db)]


@router.patch("/users/{user_id}/role", response_model=AdminUserRead)
def change_user_role(
    user_id: uuid.UUID,
    payload: RoleChangeRequest,
    _admin: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> AdminUserRead:
    updated = admin_service.change_user_role(db, user_id, payload.role)
    return AdminUserRead.from_user(updated)


@router.get("/roles", response_model=list[AdminRoleRead])
def list_roles(
    _admin: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> list[AdminRoleRead]:
    roles = db.scalars(select(Role).order_by(Role.name)).all()
    return [AdminRoleRead(id=r.id, name=r.name, description=r.description) for r in roles]


@router.get("/stats", response_model=AdminStatsRead)
def get_stats(
    _admin: User = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> AdminStatsRead:
    return AdminStatsRead(**admin_service.get_admin_stats(db))
