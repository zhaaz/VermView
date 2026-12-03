from __future__ import annotations

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from vermview.models.base import Base, TimestampMixin


class CalendarCategory(TimestampMixin, Base):
    __tablename__ = "calendar_categories"
    __table_args__ = (
        CheckConstraint("length(color) = 7", name="ck_calendar_categories_color"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    color: Mapped[str] = mapped_column(String(7))
    symbol: Mapped[str | None] = mapped_column(String(12))
    blocks_availability: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
