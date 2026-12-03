"""Add invoice payment tracking."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261202_10"
down_revision: str | None = "20261114_09"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("invoices") as batch_op:
        batch_op.add_column(
            sa.Column(
                "payment_status",
                sa.String(20),
                nullable=False,
                server_default="open",
            )
        )
        batch_op.add_column(sa.Column("paid_at", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("payment_note", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("invoices") as batch_op:
        batch_op.drop_column("payment_note")
        batch_op.drop_column("paid_at")
        batch_op.drop_column("payment_status")
