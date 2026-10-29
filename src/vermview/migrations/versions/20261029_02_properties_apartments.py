"""Add properties and require apartment owner and property assignments."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261029_02"
down_revision: str | None = "20261028_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    apartment_count = connection.scalar(sa.text("SELECT COUNT(*) FROM apartments"))
    if apartment_count:
        raise RuntimeError(
            "Die Pflichtzuordnung kann nicht automatisch gesetzt werden, weil bereits Apartments "
            "vorhanden sind. Bitte die bestehenden Datensätze vor der Migration zuordnen."
        )

    op.create_table(
        "properties",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("street", sa.String(150), nullable=False),
        sa.Column("house_number", sa.String(30), nullable=False),
        sa.Column("address_extra", sa.String(150), nullable=True),
        sa.Column("postal_code", sa.String(20), nullable=False),
        sa.Column("city", sa.String(120), nullable=False),
        sa.Column("country", sa.String(100), nullable=False),
        sa.Column("guest_information", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_properties_code", "properties", ["code"], unique=True)

    with op.batch_alter_table("apartments") as batch_op:
        batch_op.add_column(sa.Column("property_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_apartments_property_id", ["property_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_apartments_property_id_properties",
            "properties",
            ["property_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    with op.batch_alter_table("apartments") as batch_op:
        batch_op.alter_column("owner_id", existing_type=sa.Integer(), nullable=False)
        batch_op.alter_column("property_id", existing_type=sa.Integer(), nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("apartments") as batch_op:
        batch_op.alter_column("owner_id", existing_type=sa.Integer(), nullable=True)
        batch_op.drop_constraint("fk_apartments_property_id_properties", type_="foreignkey")
        batch_op.drop_index("ix_apartments_property_id")
        batch_op.drop_column("property_id")
    op.drop_index("ix_properties_code", table_name="properties")
    op.drop_table("properties")
