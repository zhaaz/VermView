from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vermview.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from vermview.models.apartment_block import ApartmentBlock
    from vermview.models.booking import Booking
    from vermview.models.owner import Owner
    from vermview.models.property import Property


class Apartment(TimestampMixin, Base):
    __tablename__ = "apartments"
    __table_args__ = (CheckConstraint("max_guests >= 1", name="ck_apartments_max_guests_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    owner_id: Mapped[int] = mapped_column(ForeignKey("owners.id", ondelete="RESTRICT"), index=True)
    property_id: Mapped[int] = mapped_column(
        ForeignKey("properties.id", ondelete="RESTRICT"), index=True
    )
    color: Mapped[str] = mapped_column(String(7), default="#4F6BED")
    description: Mapped[str | None] = mapped_column(Text)
    size_sqm: Mapped[float | None] = mapped_column(Float)
    max_guests: Mapped[int] = mapped_column(Integer, default=1)
    equipment: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    owner: Mapped[Owner] = relationship(back_populates="apartments")
    property: Mapped[Property] = relationship(back_populates="apartments")
    bookings: Mapped[list[Booking]] = relationship(back_populates="apartment", passive_deletes=True)
    blocks: Mapped[list[ApartmentBlock]] = relationship(
        back_populates="apartment", passive_deletes=True
    )
