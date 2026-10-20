"""add processing_progress and processing_stage to documents

Revision ID: e3f1a2b4c5d6
Revises: 079a619602c5
Create Date: 2026-10-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e3f1a2b4c5d6'
down_revision: Union[str, None] = '079a619602c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('documents', sa.Column('processing_progress', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('documents', sa.Column('processing_stage', sa.String(length=60), nullable=True))


def downgrade() -> None:
    op.drop_column('documents', 'processing_stage')
    op.drop_column('documents', 'processing_progress')
