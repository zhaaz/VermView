"""Add calendar V2 sources, split groups and configurable categories."""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "20261113_08"
down_revision: str | None = "20261108_07"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.add_column(
            sa.Column("source", sa.String(30), nullable=False, server_default="direct")
        )
        batch_op.add_column(sa.Column("split_group", sa.String(36), nullable=True))
        batch_op.create_index("ix_bookings_source", ["source"])
        batch_op.create_index("ix_bookings_split_group", ["split_group"])
    op.execute(
        "UPDATE bookings SET status = 'offer', reservation_expires_at = NULL "
        "WHERE status = 'reserved'"
    )

    op.create_table(
        "calendar_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("color", sa.String(7), nullable=False),
        sa.Column("symbol", sa.String(12), nullable=True),
        sa.Column("blocks_availability", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(color) = 7", name="ck_calendar_categories_color"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_calendar_categories_is_active", "calendar_categories", ["is_active"])
    categories = sa.table(
        "calendar_categories",
        sa.column("name", sa.String),
        sa.column("color", sa.String),
        sa.column("symbol", sa.String),
        sa.column("blocks_availability", sa.Boolean),
        sa.column("is_active", sa.Boolean),
        sa.column("is_system", sa.Boolean),
        sa.column("sort_order", sa.Integer),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    now = datetime.now(UTC)
    op.bulk_insert(
        categories,
        [
            {
                "name": name,
                "color": color,
                "symbol": symbol,
                "blocks_availability": True,
                "is_active": True,
                "is_system": True,
                "sort_order": order,
                "created_at": now,
                "updated_at": now,
            }
            for order, (name, color, symbol) in enumerate(
                (
                    ("Aufenthalt", "#2563EB", ""),
                    ("Reinigung", "#14B8A6", "🧹"),
                    ("Wartung", "#F97316", "🔧"),
                    ("Eigennutzung", "#8B5CF6", "⌂"),
                    ("Sperrzeit", "#64748B", "⛔"),
                    ("Sonstiges", "#71717A", "•"),
                )
            )
        ],
    )
    with op.batch_alter_table("apartment_blocks") as batch_op:
        batch_op.add_column(sa.Column("category_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_apartment_blocks_category_id", ["category_id"])
        batch_op.create_foreign_key(
            "fk_apartment_blocks_category_id",
            "calendar_categories",
            ["category_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.execute(
        "UPDATE apartment_blocks SET category_id = ("
        "SELECT id FROM calendar_categories WHERE name = CASE reason "
        "WHEN 'cleaning' THEN 'Reinigung' WHEN 'maintenance' THEN 'Wartung' "
        "WHEN 'owner_use' THEN 'Eigennutzung' ELSE 'Sonstiges' END)"
    )


def downgrade() -> None:
    with op.batch_alter_table("apartment_blocks") as batch_op:
        batch_op.drop_constraint("fk_apartment_blocks_category_id", type_="foreignkey")
        batch_op.drop_index("ix_apartment_blocks_category_id")
        batch_op.drop_column("category_id")
    op.drop_index("ix_calendar_categories_is_active", table_name="calendar_categories")
    op.drop_table("calendar_categories")
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.drop_index("ix_bookings_split_group")
        batch_op.drop_index("ix_bookings_source")
        batch_op.drop_column("split_group")
        batch_op.drop_column("source")
