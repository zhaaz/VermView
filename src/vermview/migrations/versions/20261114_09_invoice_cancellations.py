"""Add invoice source offers and immutable cancellation documents."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261114_09"
down_revision: str | None = "20261113_08"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("invoices") as batch_op:
        batch_op.add_column(sa.Column("source_offer_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_invoices_source_offer_id", ["source_offer_id"])
        batch_op.create_foreign_key(
            "fk_invoices_source_offer_id",
            "offers",
            ["source_offer_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_table(
        "invoice_cancellations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cancellation_number", sa.String(40), nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("net_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("gross_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_items_snapshot", sa.Text(), nullable=False),
        sa.Column("pdf_path", sa.Text(), nullable=False),
        sa.Column("document_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("cancellation_number"),
        sa.UniqueConstraint("invoice_id"),
    )
    op.create_index(
        "ix_invoice_cancellations_cancellation_number",
        "invoice_cancellations",
        ["cancellation_number"],
        unique=True,
    )
    op.create_index(
        "ix_invoice_cancellations_invoice_id",
        "invoice_cancellations",
        ["invoice_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_invoice_cancellations_invoice_id", table_name="invoice_cancellations"
    )
    op.drop_index(
        "ix_invoice_cancellations_cancellation_number",
        table_name="invoice_cancellations",
    )
    op.drop_table("invoice_cancellations")
    with op.batch_alter_table("invoices") as batch_op:
        batch_op.drop_constraint("fk_invoices_source_offer_id", type_="foreignkey")
        batch_op.drop_index("ix_invoices_source_offer_id")
        batch_op.drop_column("source_offer_id")
