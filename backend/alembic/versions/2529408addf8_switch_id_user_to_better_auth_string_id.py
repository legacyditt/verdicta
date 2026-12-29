"""switch id_user to better auth string id

Revision ID: 2529408addf8
Revises: 22135d597fee
Create Date: 2026-12-26 12:39:32.884509
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "2529408addf8"
down_revision: str | Sequence[str] | None = "22135d597fee"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply schema changes for this revision."""
    # Drop the FK constraint before changing column type so PostgreSQL accepts VARCHAR.
    op.drop_constraint(
        op.f("tbl_dokumen_putusan_id_user_fkey"),
        "tbl_dokumen_putusan",
        type_="foreignkey",
    )
    op.alter_column(
        "tbl_dokumen_putusan",
        "id_user",
        existing_type=sa.INTEGER(),
        type_=sa.String(length=64),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Revert schema changes for this revision."""
    op.alter_column(
        "tbl_dokumen_putusan",
        "id_user",
        existing_type=sa.String(length=64),
        type_=sa.INTEGER(),
        existing_nullable=False,
        postgresql_using="id_user::integer",
    )
    op.create_foreign_key(
        op.f("tbl_dokumen_putusan_id_user_fkey"),
        "tbl_dokumen_putusan",
        "tbl_user",
        ["id_user"],
        ["id_user"],
        ondelete="CASCADE",
    )