"""Add immutable offer documents with snapshots."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261108_07"
down_revision: str | None = "20261031_06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "offers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("offer_number", sa.String(40), nullable=False),
        sa.Column("booking_id", sa.Integer(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("service_start", sa.Date(), nullable=False),
        sa.Column("service_end", sa.Date(), nullable=False),
        sa.Column("gross_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("customer_snapshot", sa.Text(), nullable=False),
        sa.Column("issuer_snapshot", sa.Text(), nullable=False),
        sa.Column("line_items_snapshot", sa.Text(), nullable=False),
        sa.Column("pdf_path", sa.Text(), nullable=False),
        sa.Column("document_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("offer_number"),
    )
    op.create_index("ix_offers_booking_id", "offers", ["booking_id"])
    op.create_index("ix_offers_offer_number", "offers", ["offer_number"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_offers_offer_number", table_name="offers")
    op.drop_index("ix_offers_booking_id", table_name="offers")
    op.drop_table("offers")
