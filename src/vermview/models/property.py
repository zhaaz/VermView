from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vermview.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from vermview.models.apartment import Apartment


class Property(TimestampMixin, Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    street: Mapped[str] = mapped_column(String(150))
    house_number: Mapped[str] = mapped_column(String(30))
    address_extra: Mapped[str | None] = mapped_column(String(150))
    postal_code: Mapped[str] = mapped_column(String(20))
    city: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(String(100), default="Deutschland")
    guest_information: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    apartments: Mapped[list[Apartment]] = relationship(back_populates="property")

    @property
    def display_address(self) -> str:
        street = " ".join(part for part in (self.street, self.house_number) if part)
        city = " ".join(part for part in (self.postal_code, self.city) if part)
        return ", ".join(part for part in (street, city) if part)
