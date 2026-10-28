"""Initial owner, apartment, customer and audit tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261028_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamp_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def contact_columns() -> list[sa.Column]:
    return [
        sa.Column("company_name", sa.String(200), nullable=True),
        sa.Column("first_name", sa.String(100), nullable=True),
        sa.Column("last_name", sa.String(100), nullable=True),
        sa.Column("contact_person", sa.String(200), nullable=True),
        sa.Column("email", sa.String(254), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("mobile", sa.String(50), nullable=True),
        sa.Column("street", sa.String(150), nullable=True),
        sa.Column("house_number", sa.String(30), nullable=True),
        sa.Column("address_extra", sa.String(150), nullable=True),
        sa.Column("postal_code", sa.String(20), nullable=True),
        sa.Column("city", sa.String(120), nullable=True),
        sa.Column("country", sa.String(100), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "owners",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_number", sa.String(30), nullable=False),
        sa.Column("owner_type", sa.String(20), nullable=False),
        *contact_columns(),
        *timestamp_columns(),
        sa.UniqueConstraint("owner_number"),
    )
    op.create_index("ix_owners_owner_number", "owners", ["owner_number"], unique=True)

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_number", sa.String(30), nullable=False),
        sa.Column("customer_type", sa.String(20), nullable=False),
        *contact_columns(),
        *timestamp_columns(),
        sa.UniqueConstraint("customer_number"),
    )
    op.create_index("ix_customers_customer_number", "customers", ["customer_number"], unique=True)

    op.create_table(
        "apartments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=True),
        sa.Column("color", sa.String(7), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("size_sqm", sa.Float(), nullable=True),
        sa.Column("equipment", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_apartments_code", "apartments", ["code"], unique=True)
    op.create_index("ix_apartments_owner_id", "apartments", ["owner_id"], unique=False)

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("changes_json", sa.Text(), nullable=True),
        sa.Column("app_version", sa.String(30), nullable=False),
    )
    op.create_index("ix_audit_events_category", "audit_events", ["category"], unique=False)
    op.create_index("ix_audit_events_occurred_at", "audit_events", ["occurred_at"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("apartments")
    op.drop_table("customers")
    op.drop_table("owners")

