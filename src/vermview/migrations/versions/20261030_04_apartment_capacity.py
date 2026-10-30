"""Add maximum guest capacity to apartments."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261030_04"
down_revision: str | None = "20261030_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # SQLite may leave this Alembic working table behind after an interrupted
    # batch migration. Revision 04 is still pending in that case, so the real
    # apartments table remains authoritative.
    op.execute("DROP TABLE IF EXISTS _alembic_tmp_apartments")
    op.add_column(
        "apartments",
        sa.Column(
            "max_guests",
            sa.Integer(),
            sa.CheckConstraint("max_guests >= 1"),
            nullable=False,
            server_default="1",
        ),
    )


def downgrade() -> None:
    op.drop_column("apartments", "max_guests")
