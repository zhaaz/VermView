"""Add maximum guest capacity to apartments."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261030_04"
down_revision: str | None = "20261030_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("apartments") as batch_op:
        batch_op.add_column(
            sa.Column("max_guests", sa.Integer(), nullable=False, server_default="1")
        )
        batch_op.create_check_constraint("ck_apartments_max_guests_positive", "max_guests >= 1")


def downgrade() -> None:
    with op.batch_alter_table("apartments") as batch_op:
        batch_op.drop_constraint("ck_apartments_max_guests_positive", type_="check")
        batch_op.drop_column("max_guests")
