import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    department: str | None = None
    # Self-registration always lands in EMPLOYEE; only an ADMIN can elevate
    # a role afterward (Phase 12 admin endpoints) — a register payload can
    # never grant itself ADMIN/HR/FINANCE.


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    department: str | None
    role: RoleRead
    is_active: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
