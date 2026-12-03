from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from vermview.models import ApartmentBlock, Booking

BLOCKING_BOOKING_STATUSES = ("offer", "reserved", "booked", "completed")


def ensure_booking_available(
    session: Session,
    *,
    apartment_id: int,
    start_date: date,
    end_date: date,
    status: str,
    exclude_booking_id: int | None = None,
) -> None:
    if status not in BLOCKING_BOOKING_STATUSES:
        return
    conflicting_booking = _conflicting_booking_number(
        session,
        apartment_id=apartment_id,
        start_date=start_date,
        end_date=end_date,
        exclude_booking_id=exclude_booking_id,
    )
    if conflicting_booking is not None:
        raise ValueError(f"Der Zeitraum überschneidet sich mit dem Vorgang {conflicting_booking}.")
    if _has_conflicting_block(
        session,
        apartment_id=apartment_id,
        start_date=start_date,
        end_date=end_date,
        candidate_end_inclusive=False,
    ):
        raise ValueError("Der Zeitraum überschneidet sich mit einer Unterkunfts-Sperrzeit.")


def ensure_block_available(
    session: Session,
    *,
    apartment_id: int,
    start_date: date,
    end_date: date,
    exclude_block_id: int | None = None,
) -> None:
    conflicting_booking = _conflicting_booking_number(
        session,
        apartment_id=apartment_id,
        start_date=start_date,
        end_date=end_date,
        candidate_end_inclusive=True,
    )
    if conflicting_booking is not None:
        raise ValueError(f"Die Sperrzeit überschneidet sich mit dem Vorgang {conflicting_booking}.")
    if _has_conflicting_block(
        session,
        apartment_id=apartment_id,
        start_date=start_date,
        end_date=end_date,
        exclude_block_id=exclude_block_id,
        candidate_end_inclusive=True,
    ):
        raise ValueError("Die Sperrzeit überschneidet sich mit einer vorhandenen Sperrzeit.")


def _conflicting_booking_number(
    session: Session,
    *,
    apartment_id: int,
    start_date: date,
    end_date: date,
    exclude_booking_id: int | None = None,
    candidate_end_inclusive: bool = False,
) -> str | None:
    arrival_comparison = (
        Booking.arrival_date <= end_date
        if candidate_end_inclusive
        else Booking.arrival_date < end_date
    )
    statement = select(Booking.booking_number).where(
        Booking.apartment_id == apartment_id,
        Booking.status.in_(BLOCKING_BOOKING_STATUSES),
        arrival_comparison,
        Booking.departure_date > start_date,
    )
    if exclude_booking_id is not None:
        statement = statement.where(Booking.id != exclude_booking_id)
    return session.scalar(statement.limit(1))


def _has_conflicting_block(
    session: Session,
    *,
    apartment_id: int,
    start_date: date,
    end_date: date,
    exclude_block_id: int | None = None,
    candidate_end_inclusive: bool,
) -> bool:
    start_comparison = (
        ApartmentBlock.start_date <= end_date
        if candidate_end_inclusive
        else ApartmentBlock.start_date < end_date
    )
    statement = select(ApartmentBlock.id).where(
        ApartmentBlock.apartment_id == apartment_id,
        start_comparison,
        ApartmentBlock.end_date >= start_date,
    )
    if exclude_block_id is not None:
        statement = statement.where(ApartmentBlock.id != exclude_block_id)
    return session.scalar(statement.limit(1)) is not None
