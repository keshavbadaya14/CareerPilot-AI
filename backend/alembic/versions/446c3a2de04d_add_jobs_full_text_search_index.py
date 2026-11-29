"""add jobs full text search index

Revision ID: 446c3a2de04d
Revises: a1b9fba45d45
Create Date: 2026-11-29 02:03:55.028127

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '446c3a2de04d'
down_revision: Union[str, Sequence[str], None] = 'a1b9fba45d45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.execute(
        """
        CREATE INDEX ix_jobs_search_fts
        ON jobs
        USING GIN (
            to_tsvector(
                'english',
                title || ' ' || description
            )
        )
        """
    )


def downgrade() -> None:

    op.execute(
        "DROP INDEX ix_jobs_search_fts"
    )