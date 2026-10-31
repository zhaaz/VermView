from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Booking


@dataclass(frozen=True, slots=True)
class ApartmentReport:
    code: str
    name: str
    max_guests: int
    occupied_days: int
    reservations: int
    bookings: int
    revenue: Decimal


@dataclass(frozen=True, slots=True)
class AnnualReport:
    year: int
    active_apartments: int
    occupied_days: int
    reservations: int
    bookings: int
    revenue: Decimal
    apartments: list[ApartmentReport]


class ReportingService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def annual_report(self, year: int) -> AnnualReport:
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        with self._session_factory() as session:
            apartments = list(
                session.scalars(
                    select(Apartment)
                    .where(Apartment.is_active.is_(True))
                    .order_by(Apartment.code, Apartment.name)
                )
            )
            bookings = list(
                session.scalars(
                    select(Booking).where(
                        Booking.status.in_(("reserved", "booked", "completed")),
                        Booking.arrival_date <= end,
                        Booking.departure_date >= start,
                    )
                )
            )

        rows: list[ApartmentReport] = []
        for apartment in apartments:
            relevant = [item for item in bookings if item.apartment_id == apartment.id]
            occupied_days = sum(
                (min(item.departure_date, end) - max(item.arrival_date, start)).days + 1
                for item in relevant
            )
            reservations = sum(item.status == "reserved" for item in relevant)
            confirmed = [item for item in relevant if item.status in ("booked", "completed")]
            rows.append(
                ApartmentReport(
                    code=apartment.code,
                    name=apartment.name,
                    max_guests=apartment.max_guests,
                    occupied_days=occupied_days,
                    reservations=reservations,
                    bookings=len(confirmed),
                    revenue=sum((item.total_gross for item in confirmed), Decimal("0.00")),
                )
            )
        return AnnualReport(
            year=year,
            active_apartments=len(apartments),
            occupied_days=sum(item.occupied_days for item in rows),
            reservations=sum(item.reservations for item in rows),
            bookings=sum(item.bookings for item in rows),
            revenue=sum((item.revenue for item in rows), Decimal("0.00")),
            apartments=rows,
        )
