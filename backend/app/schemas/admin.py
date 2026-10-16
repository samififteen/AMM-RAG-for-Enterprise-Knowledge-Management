import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminRoleRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None = None


class AdminUserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    department: str | None
    role: AdminRoleRead
    is_active: bool
    created_at: datetime

    @classmethod
    def from_user(cls, user) -> "AdminUserRead":
        return cls(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            department=user.department,
            role=AdminRoleRead(id=user.role.id, name=user.role.name, description=user.role.description),
            is_active=user.is_active,
            created_at=user.created_at,
        )


class RoleChangeRequest(BaseModel):
    role: str = Field(min_length=1, max_length=50, description="Role name, e.g. 'HR', 'MANAGER'")


class GrantDocumentPermissionRequest(BaseModel):
    role: str = Field(min_length=1, max_length=50, description="Role name to grant access to")


class DocumentPermissionRead(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    role: str

    @classmethod
    def from_permission(cls, permission) -> "DocumentPermissionRead":
        return cls(id=permission.id, document_id=permission.document_id, role=permission.role.name)


class DocumentCountRead(BaseModel):
    document_id: uuid.UUID
    file_name: str
    count: int


class ModalityCountRead(BaseModel):
    modality: str
    count: int


class AgentStatRead(BaseModel):
    agent_name: str
    avg_latency_ms: float
    completed_count: int
    failed_count: int


class AdminStatsRead(BaseModel):
    total_documents: int
    total_users: int
    total_queries: int
    average_confidence: float | None
    low_confidence_queries: int
    failed_ingestion_jobs: int
    document_status_breakdown: dict[str, int]
    most_queried_documents: list[DocumentCountRead]
    most_used_modalities: list[ModalityCountRead]
    agent_execution_stats: list[AgentStatRead]
