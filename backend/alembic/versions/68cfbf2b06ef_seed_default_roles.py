"""seed default roles

Revision ID: 68cfbf2b06ef
Revises: c8c2b6c3109a
Create Date: 2026-09-04 17:19:47.831335

"""
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = '68cfbf2b06ef'
down_revision: Union[str, None] = 'c8c2b6c3109a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ROLES = [
    ("ADMIN", "Full platform access, including admin dashboard and user management."),
    ("MANAGER", "Departmental oversight and elevated document access."),
    ("EMPLOYEE", "Default role for self-registered users."),
    ("HR", "Access to HR policy and employee-related documents."),
    ("FINANCE", "Access to financial reports and spreadsheets."),
    ("VIEWER", "Read-only access to non-restricted documents."),
]

roles_table = table(
    "roles",
    column("id", UUID(as_uuid=True)),
    column("name", sa.String),
    column("description", sa.String),
)


def upgrade() -> None:
    op.bulk_insert(
        roles_table,
        [
            {"id": uuid.uuid4(), "name": name, "description": description}
            for name, description in ROLES
        ],
    )


def downgrade() -> None:
    op.execute(
        roles_table.delete().where(
            roles_table.c.name.in_([name for name, _ in ROLES])
        )
    )
