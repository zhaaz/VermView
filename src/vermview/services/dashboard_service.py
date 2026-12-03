from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from vermview.models import Apartment, Booking, Invoice


@dataclass(frozen=True, slots=True)
class DashboardBooking:
    booking_number: str
    apartment: str
    guest: str


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    arrivals: tuple[DashboardBooking, ...]
    departures: tuple[DashboardBooking, ...]
    occupied_apartments: int
    free_apartments: int
    active_apartments: int
    expired_reservations: int
    unpaid_invoices: int
    unpaid_total: Decimal
    latest_backup: datetime | None


class DashboardService:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        backups_path: Path,
    ) -> None:
        self.session_factory = session_factory
        self.backups_path = backups_path

    def summary(
        self,
        *,
        today: date | None = None,
        now: datetime | None = None,
    ) -> DashboardSummary:
        today = today or date.today()
        now = now or datetime.now(UTC)
        with self.session_factory() as session:
            active_apartments = list(
                session.scalars(
                    select(Apartment)
                    .where(Apartment.is_active.is_(True))
                    .order_by(Apartment.code)
                )
            )
            active_ids = {item.id for item in active_apartments}
            bookings = list(
                session.scalars(
                    select(Booking)
                    .options(joinedload(Booking.apartment))
                    .where(
                        Booking.status.in_(("reserved", "booked", "completed")),
                        Booking.apartment_id.in_(active_ids),
                    )
                )
            ) if active_ids else []
            invoices = list(
                session.scalars(
                    select(Invoice)
                    .options(joinedload(Invoice.cancellation))
                    .where(Invoice.payment_status.in_(("open", "partial")))
                )
            )

        arrivals = tuple(
            self._booking_row(item)
            for item in sorted(bookings, key=lambda value: value.booking_number)
            if item.arrival_date == today and item.status in ("booked", "completed")
        )
        departures = tuple(
            self._booking_row(item)
            for item in sorted(bookings, key=lambda value: value.booking_number)
            if item.departure_date == today and item.status in ("booked", "completed")
        )
        occupied_ids = {
            item.apartment_id
            for item in bookings
            if item.status in ("booked", "completed")
            and item.arrival_date <= today < item.departure_date
        }
        expired_reservations = sum(
            item.status == "reserved"
            and item.reservation_expires_at is not None
            and self._as_utc(item.reservation_expires_at) < self._as_utc(now)
            for item in bookings
        )
        uncancelled = [item for item in invoices if item.cancellation is None]
        return DashboardSummary(
            arrivals=arrivals,
            departures=departures,
            occupied_apartments=len(occupied_ids),
            free_apartments=max(0, len(active_apartments) - len(occupied_ids)),
            active_apartments=len(active_apartments),
            expired_reservations=expired_reservations,
            unpaid_invoices=len(uncancelled),
            unpaid_total=sum((item.gross_amount for item in uncancelled), Decimal("0.00")),
            latest_backup=self._latest_backup(),
        )

    @staticmethod
    def _booking_row(booking: Booking) -> DashboardBooking:
        return DashboardBooking(
            booking_number=booking.booking_number,
            apartment=f"{booking.apartment.code} – {booking.apartment.name}",
            guest=booking.guest_name or "–",
        )

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)

    def _latest_backup(self) -> datetime | None:
        backups = list(self.backups_path.glob("*.vvbackup")) if self.backups_path.exists() else []
        if not backups:
            return None
        latest = max(backups, key=lambda item: item.stat().st_mtime)
        return datetime.fromtimestamp(latest.stat().st_mtime).astimezone()
