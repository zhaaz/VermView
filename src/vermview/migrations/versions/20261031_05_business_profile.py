"""Add business profile for document issuer data."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261031_05"
down_revision: str | None = "20261030_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "business_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_name", sa.String(200), nullable=True),
        sa.Column("first_name", sa.String(100), nullable=True),
        sa.Column("last_name", sa.String(100), nullable=True),
        sa.Column("contact_person", sa.String(200), nullable=True),
        sa.Column("street", sa.String(150), nullable=True),
        sa.Column("house_number", sa.String(30), nullable=True),
        sa.Column("address_extra", sa.String(150), nullable=True),
        sa.Column("postal_code", sa.String(20), nullable=True),
        sa.Column("city", sa.String(120), nullable=True),
        sa.Column("country", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("website", sa.String(254), nullable=True),
        sa.Column("tax_number", sa.String(80), nullable=True),
        sa.Column("vat_id", sa.String(40), nullable=True),
        sa.Column("bank_name", sa.String(150), nullable=True),
        sa.Column("iban", sa.String(50), nullable=True),
        sa.Column("bic", sa.String(20), nullable=True),
        sa.Column("invoice_footer", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("business_profiles")
