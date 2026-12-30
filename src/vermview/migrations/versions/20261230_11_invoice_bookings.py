"""Link every billed stay to its invoice, including existing invoices."""
import sqlalchemy as sa
from alembic import op

revision = "20261230_11"
down_revision = "20261202_10"


def upgrade():
    op.create_table(
        "invoice_bookings",
        sa.Column("booking_id", sa.Integer, sa.ForeignKey("bookings.id"), primary_key=True),
        sa.Column("invoice_id", sa.Integer, sa.ForeignKey("invoices.id"), nullable=False),
    )
    op.create_index("ix_invoice_bookings_invoice", "invoice_bookings", ["invoice_id"])
    op.execute("INSERT INTO invoice_bookings SELECT booking_id, id FROM invoices")


def downgrade():
    if op.get_bind().scalar(sa.text(
        "SELECT count(*) FROM invoice_bookings b JOIN invoices i ON b.invoice_id=i.id "
        "WHERE b.booking_id != i.booking_id"
    )):
        raise RuntimeError("Sammelrechnungen verhindern die Rueckstufung.")
    op.drop_table("invoice_bookings")
