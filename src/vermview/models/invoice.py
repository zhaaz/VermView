from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Table, Column, Integer, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from vermview.models.base import Base, utc_now

if TYPE_CHECKING:
    from vermview.models.booking import Booking
    from vermview.models.invoice_cancellation import InvoiceCancellation
    from vermview.models.offer import Offer


invoice_bookings = Table(
    "invoice_bookings", Base.metadata,
    Column("booking_id", Integer, ForeignKey("bookings.id"), primary_key=True),
    Column("invoice_id", Integer, ForeignKey("invoices.id"), nullable=False),
)


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="RESTRICT"), unique=True, index=True
    )
    source_offer_id: Mapped[int | None] = mapped_column(
        ForeignKey("offers.id", ondelete="SET NULL"), index=True
    )
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    service_start: Mapped[date] = mapped_column(Date)
    service_end: Mapped[date] = mapped_column(Date)
    net_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    customer_snapshot: Mapped[str] = mapped_column(Text)
    issuer_snapshot: Mapped[str] = mapped_column(Text)
    line_items_snapshot: Mapped[str] = mapped_column(Text)
    pdf_path: Mapped[str] = mapped_column(Text)
    document_hash: Mapped[str] = mapped_column(String(64))
    payment_status: Mapped[str] = mapped_column(String(20), default="open")
    paid_at: Mapped[date | None] = mapped_column(Date)
    payment_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    booking: Mapped[Booking] = relationship()
    bookings: Mapped[list[Booking]] = relationship(
        secondary=invoice_bookings, order_by="Booking.id", viewonly=True
    )
    source_offer: Mapped[Offer | None] = relationship()
    cancellation: Mapped[InvoiceCancellation | None] = relationship(
        back_populates="invoice", uselist=False
    )
