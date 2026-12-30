from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vermview.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from vermview.models.apartment import Apartment
    from vermview.models.customer import Customer
    from vermview.models.invoice import Invoice
    from vermview.models.offer import Offer

BOOKING_STATUSES = ("offer", "reserved", "booked", "completed", "cancelled")
BOOKING_SOURCES = ("direct", "booking_com")
PAYMENT_STATUSES = ("open", "partial", "paid")


class Booking(TimestampMixin, Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "status IN ('offer', 'reserved', 'booked', 'completed', 'cancelled')",
            name="ck_bookings_status",
        ),
        CheckConstraint(
            "payment_status IN ('open', 'partial', 'paid')",
            name="ck_bookings_payment_status",
        ),
        CheckConstraint("arrival_date <= departure_date", name="ck_bookings_date_order"),
        CheckConstraint("total_net >= 0", name="ck_bookings_total_net_nonnegative"),
        CheckConstraint("tax_rate >= 0", name="ck_bookings_tax_rate_nonnegative"),
        CheckConstraint("total_gross >= 0", name="ck_bookings_total_gross_nonnegative"),
        CheckConstraint("guest_count >= 1", name="ck_bookings_guest_count_positive"),
        CheckConstraint("billable_nights >= 0", name="ck_bookings_nights_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    apartment_id: Mapped[int] = mapped_column(
        ForeignKey("apartments.id", ondelete="RESTRICT"), index=True
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), index=True)
    source: Mapped[str] = mapped_column(String(30), default="direct", index=True)
    split_group: Mapped[str | None] = mapped_column(String(36), index=True)
    arrival_date: Mapped[date] = mapped_column(Date, index=True)
    departure_date: Mapped[date] = mapped_column(Date, index=True)
    total_net: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    total_gross: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    guest_name: Mapped[str | None] = mapped_column(String(200))
    guest_count: Mapped[int] = mapped_column(Integer, default=1)
    billable_nights: Mapped[int] = mapped_column(Integer, default=0)
    reservation_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payment_status: Mapped[str] = mapped_column(String(20), default="open")
    payment_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)

    apartment: Mapped[Apartment] = relationship(back_populates="bookings")
    customer: Mapped[Customer] = relationship(back_populates="bookings")
    invoice: Mapped[Invoice | None] = relationship(secondary="invoice_bookings", viewonly=True, uselist=False)
    offers: Mapped[list[Offer]] = relationship(back_populates="booking")
