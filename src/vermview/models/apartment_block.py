from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vermview.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from vermview.models.apartment import Apartment
    from vermview.models.calendar_category import CalendarCategory

BLOCK_REASONS = ("cleaning", "maintenance", "owner_use", "other")


class ApartmentBlock(TimestampMixin, Base):
    __tablename__ = "apartment_blocks"
    __table_args__ = (
        CheckConstraint("start_date <= end_date", name="ck_apartment_blocks_date_order"),
        CheckConstraint(
            "reason IN ('cleaning', 'maintenance', 'owner_use', 'other')",
            name="ck_apartment_blocks_reason",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    apartment_id: Mapped[int] = mapped_column(
        ForeignKey("apartments.id", ondelete="RESTRICT"), index=True
    )
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date] = mapped_column(Date, index=True)
    reason: Mapped[str] = mapped_column(String(30))
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("calendar_categories.id", ondelete="SET NULL"), index=True
    )
    notes: Mapped[str | None] = mapped_column(Text)

    apartment: Mapped[Apartment] = relationship(back_populates="blocks")
    category: Mapped[CalendarCategory | None] = relationship()
