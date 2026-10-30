"""Add bookings, apartment blocks and transactional number sequences."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261030_03"
down_revision: str | None = "20261029_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamp_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "number_sequences",
        sa.Column("name", sa.String(50), primary_key=True),
        sa.Column("next_value", sa.Integer(), nullable=False),
        sa.CheckConstraint("next_value >= 1", name="ck_number_sequences_next_value_positive"),
    )

    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("booking_number", sa.String(30), nullable=False),
        sa.Column("apartment_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("arrival_date", sa.Date(), nullable=False),
        sa.Column("departure_date", sa.Date(), nullable=False),
        sa.Column("total_net", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_rate", sa.Numeric(5, 2), nullable=False),
        sa.Column("total_gross", sa.Numeric(12, 2), nullable=False),
        sa.Column("guest_name", sa.String(200), nullable=True),
        sa.Column("guest_count", sa.Integer(), nullable=False),
        sa.Column("billable_nights", sa.Integer(), nullable=False),
        sa.Column("reservation_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("payment_status", sa.String(20), nullable=False),
        sa.Column("payment_date", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.CheckConstraint(
            "status IN ('offer', 'reserved', 'booked', 'completed', 'cancelled')",
            name="ck_bookings_status",
        ),
        sa.CheckConstraint(
            "payment_status IN ('open', 'partial', 'paid')",
            name="ck_bookings_payment_status",
        ),
        sa.CheckConstraint("arrival_date <= departure_date", name="ck_bookings_date_order"),
        sa.CheckConstraint("total_net >= 0", name="ck_bookings_total_net_nonnegative"),
        sa.CheckConstraint("tax_rate >= 0", name="ck_bookings_tax_rate_nonnegative"),
        sa.CheckConstraint("total_gross >= 0", name="ck_bookings_total_gross_nonnegative"),
        sa.CheckConstraint("guest_count >= 1", name="ck_bookings_guest_count_positive"),
        sa.CheckConstraint("billable_nights >= 0", name="ck_bookings_nights_nonnegative"),
        sa.ForeignKeyConstraint(["apartment_id"], ["apartments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("booking_number"),
    )
    op.create_index("ix_bookings_booking_number", "bookings", ["booking_number"], unique=True)
    op.create_index("ix_bookings_apartment_id", "bookings", ["apartment_id"], unique=False)
    op.create_index("ix_bookings_customer_id", "bookings", ["customer_id"], unique=False)
    op.create_index("ix_bookings_status", "bookings", ["status"], unique=False)
    op.create_index("ix_bookings_arrival_date", "bookings", ["arrival_date"], unique=False)
    op.create_index("ix_bookings_departure_date", "bookings", ["departure_date"], unique=False)

    op.create_table(
        "apartment_blocks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("apartment_id", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.String(30), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.CheckConstraint(
            "reason IN ('cleaning', 'maintenance', 'owner_use', 'other')",
            name="ck_apartment_blocks_reason",
        ),
        sa.CheckConstraint(
            "start_date <= end_date",
            name="ck_apartment_blocks_date_order",
        ),
        sa.ForeignKeyConstraint(["apartment_id"], ["apartments.id"], ondelete="RESTRICT"),
    )
    op.create_index(
        "ix_apartment_blocks_apartment_id", "apartment_blocks", ["apartment_id"], unique=False
    )
    op.create_index(
        "ix_apartment_blocks_start_date", "apartment_blocks", ["start_date"], unique=False
    )
    op.create_index(
        "ix_apartment_blocks_end_date", "apartment_blocks", ["end_date"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_apartment_blocks_end_date", table_name="apartment_blocks")
    op.drop_index("ix_apartment_blocks_start_date", table_name="apartment_blocks")
    op.drop_index("ix_apartment_blocks_apartment_id", table_name="apartment_blocks")
    op.drop_table("apartment_blocks")

    op.drop_index("ix_bookings_departure_date", table_name="bookings")
    op.drop_index("ix_bookings_arrival_date", table_name="bookings")
    op.drop_index("ix_bookings_status", table_name="bookings")
    op.drop_index("ix_bookings_customer_id", table_name="bookings")
    op.drop_index("ix_bookings_apartment_id", table_name="bookings")
    op.drop_index("ix_bookings_booking_number", table_name="bookings")
    op.drop_table("bookings")
    op.drop_table("number_sequences")
