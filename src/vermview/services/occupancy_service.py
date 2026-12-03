from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview.models import Apartment, ApartmentBlock, Booking
from vermview.services.availability_service import BLOCKING_BOOKING_STATUSES


@dataclass(frozen=True, slots=True)
class CalendarData:
    apartments: list[Apartment]
    bookings: list[Booking]
    blocks: list[ApartmentBlock]


class OccupancyService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_available_apartments(
        self, *, start_date: date, end_date: date, guest_count: int
    ) -> list[Apartment]:
        if start_date > end_date:
            raise ValueError("Die Abreise darf nicht vor der Anreise liegen.")
        if guest_count < 1:
            raise ValueError("Die Gästezahl muss mindestens 1 betragen.")

        with self._session_factory() as session:
            apartments = list(
                session.scalars(
                    select(Apartment)
                    .options(selectinload(Apartment.property), selectinload(Apartment.owner))
                    .where(
                        Apartment.is_active.is_(True),
                        Apartment.max_guests >= guest_count,
                    )
                    .order_by(Apartment.code, Apartment.name)
                )
            )
            if not apartments:
                return []
            apartment_ids = [item.id for item in apartments]
            occupied_ids = set(
                session.scalars(
                    select(Booking.apartment_id).where(
                        Booking.apartment_id.in_(apartment_ids),
                        Booking.status.in_(BLOCKING_BOOKING_STATUSES),
                        Booking.arrival_date < end_date,
                        Booking.departure_date > start_date,
                    )
                )
            )
            occupied_ids.update(
                session.scalars(
                    select(ApartmentBlock.apartment_id).where(
                        ApartmentBlock.apartment_id.in_(apartment_ids),
                        ApartmentBlock.start_date < end_date,
                        ApartmentBlock.end_date >= start_date,
                    )
                )
            )
            return [item for item in apartments if item.id not in occupied_ids]

    def calendar_data(self, *, start_date: date, end_date: date) -> CalendarData:
        with self._session_factory() as session:
            apartments = list(
                session.scalars(
                    select(Apartment)
                    .options(selectinload(Apartment.property))
                    .where(Apartment.is_active.is_(True))
                    .order_by(Apartment.code, Apartment.name)
                )
            )
            bookings = list(
                session.scalars(
                    select(Booking)
                    .options(selectinload(Booking.customer), selectinload(Booking.apartment))
                    .where(
                        Booking.arrival_date <= end_date,
                        Booking.departure_date >= start_date,
                    )
                    .order_by(Booking.arrival_date, Booking.booking_number)
                )
            )
            blocks = list(
                session.scalars(
                    select(ApartmentBlock)
                    .options(
                        selectinload(ApartmentBlock.apartment),
                        selectinload(ApartmentBlock.category),
                    )
                    .where(
                        ApartmentBlock.start_date <= end_date,
                        ApartmentBlock.end_date >= start_date,
                    )
                    .order_by(ApartmentBlock.start_date)
                )
            )
            return CalendarData(apartments=apartments, bookings=bookings, blocks=blocks)
