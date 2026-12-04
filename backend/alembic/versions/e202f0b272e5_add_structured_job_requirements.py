"""add structured job requirements

Revision ID: e202f0b272e5
Revises: 446c3a2de04d
Create Date: 2026-11-30 19:11:19.866918

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e202f0b272e5'
down_revision: Union[str, Sequence[str], None] = '446c3a2de04d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.add_column(
        "jobs",
        sa.Column(
            "requirements",
            postgresql.JSONB(none_as_null=True),
            nullable=True
        )
    )

    op.add_column(
        "jobs",
        sa.Column(
            "requirements_checked_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.add_column(
        "jobs",
        sa.Column(
            "requirements_error",
            sa.Text(),
            nullable=True
        )
    )


def downgrade() -> None:

    op.drop_column("jobs", "requirements_error")

    op.drop_column("jobs", "requirements_checked_at")

    op.drop_column("jobs", "requirements")