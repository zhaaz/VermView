from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import Apartment, AuditEvent, Booking, Customer, Invoice, Offer
from vermview.services.availability_service import ensure_booking_available
from vermview.services.number_sequence_service import next_number

CREATABLE_STATUSES = ("offer", "reserved", "booked")
STATUS_TRANSITIONS = {
    "offer": ("offer", "reserved", "booked", "cancelled"),
    "reserved": ("reserved", "booked", "cancelled"),
    "booked": ("booked", "completed", "cancelled"),
    "completed": ("completed",),
    "cancelled": ("cancelled", "offer", "reserved", "booked"),
}


@dataclass(frozen=True, slots=True)
class BookingData:
    apartment_id: int
    customer_id: int
    status: str
    arrival_date: date
    departure_date: date
    total_gross: Decimal
    guest_name: str | None
    guest_count: int
    notes: str | None
    reservation_expires_at: datetime | None = None


class BookingService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_bookings(self) -> list[Booking]:
        with self._session_factory() as session:
            statement = (
                select(Booking)
                .options(selectinload(Booking.apartment), selectinload(Booking.customer))
                .order_by(Booking.arrival_date.desc(), Booking.booking_number.desc())
            )
            return list(session.scalars(statement))

    def get_booking(self, booking_id: int) -> Booking | None:
        with self._session_factory() as session:
            return session.scalar(
                select(Booking)
                .options(selectinload(Booking.apartment), selectinload(Booking.customer))
                .where(Booking.id == booking_id)
            )

    def has_invoice(self, booking_id: int) -> bool:
        with self._session_factory() as session:
            return (
                session.scalar(select(Invoice.id).where(Invoice.booking_id == booking_id))
                is not None
            )

    def list_history(self, booking_id: int) -> list[AuditEvent]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(AuditEvent)
                    .where(
                        AuditEvent.category == "booking",
                        AuditEvent.entity_id == booking_id,
                    )
                    .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
                )
            )

    def create_booking(self, data: BookingData) -> Booking:
        with self._session_factory.begin() as session:
            self._validate(session, data)
            ensure_booking_available(
                session,
                apartment_id=data.apartment_id,
                start_date=data.arrival_date,
                end_date=data.departure_date,
                status=data.status,
            )
            values = self._booking_values(data)
            booking = Booking(
                booking_number=next_number(session, sequence_name="booking", prefix="V", width=4),
                payment_status="open",
                payment_date=None,
                **values,
            )
            session.add(booking)
            session.flush()
            self._add_audit(
                session,
                action="created",
                booking=booking,
                summary=f"Vorgang {booking.booking_number} angelegt",
                changes=asdict(data),
            )
            return booking

    def update_booking(self, booking_id: int, data: BookingData) -> Booking:
        with self._session_factory.begin() as session:
            booking = session.get(Booking, booking_id)
            if booking is None:
                raise LookupError("Der Vorgang wurde nicht gefunden.")
            self._ensure_not_invoiced(session, booking_id)
            self._validate(session, data, current=booking)
            ensure_booking_available(
                session,
                apartment_id=data.apartment_id,
                start_date=data.arrival_date,
                end_date=data.departure_date,
                status=data.status,
                exclude_booking_id=booking_id,
            )
            values = self._booking_values(data)
            before = {field: getattr(booking, field) for field in values}
            changes = {
                field: {"old": before[field], "new": value}
                for field, value in values.items()
                if before[field] != value
            }
            for field, value in values.items():
                setattr(booking, field, value)
            if changes:
                self._add_audit(
                    session,
                    action="updated",
                    booking=booking,
                    summary=f"Vorgang {booking.booking_number} geändert",
                    changes=changes,
                )
            return booking

    def delete_booking(self, booking_id: int) -> None:
        with self._session_factory.begin() as session:
            booking = session.get(Booking, booking_id)
            if booking is None:
                raise LookupError("Der Vorgang wurde nicht gefunden.")
            self._ensure_not_invoiced(session, booking_id)
            if session.scalar(select(Offer.id).where(Offer.booking_id == booking_id)) is not None:
                raise ValueError(
                    "Für diesen Vorgang wurde bereits ein Angebot erstellt. "
                    "Er kann storniert, aber nicht endgültig gelöscht werden."
                )
            snapshot = {
                "booking_number": booking.booking_number,
                "apartment_id": booking.apartment_id,
                "customer_id": booking.customer_id,
                "status": booking.status,
                "arrival_date": booking.arrival_date,
                "departure_date": booking.departure_date,
                "total_gross": booking.total_gross,
                "guest_name": booking.guest_name,
                "guest_count": booking.guest_count,
                "notes": booking.notes,
            }
            session.delete(booking)
            session.add(
                AuditEvent(
                    category="booking",
                    action="deleted",
                    entity_type="booking",
                    entity_id=booking_id,
                    summary=f"Vorgang {booking.booking_number} gelöscht",
                    changes_json=json.dumps(snapshot, ensure_ascii=False, default=str),
                    app_version=__version__,
                )
            )

    @staticmethod
    def _ensure_not_invoiced(session: Session, booking_id: int) -> None:
        if session.scalar(select(Invoice.id).where(Invoice.booking_id == booking_id)) is not None:
            raise ValueError(
                "Für diesen Vorgang wurde bereits eine Rechnung ausgestellt. "
                "Er ist deshalb gegen Änderungen geschützt."
            )

    @staticmethod
    def _booking_values(data: BookingData) -> dict:
        return {
            **asdict(data),
            "total_net": data.total_gross,
            "tax_rate": Decimal("0.00"),
            "billable_nights": (data.departure_date - data.arrival_date).days,
        }

    @staticmethod
    def _validate(session: Session, data: BookingData, *, current: Booking | None = None) -> None:
        if current is None:
            if data.status not in CREATABLE_STATUSES:
                raise ValueError("Bitte einen gültigen Vorgangsstatus auswählen.")
        elif data.status not in STATUS_TRANSITIONS.get(current.status, (current.status,)):
            raise ValueError(
                "Dieser Statuswechsel ist nicht zulässig. Bitte den vorgesehenen "
                "Vorgangsablauf verwenden."
            )
        if data.arrival_date > data.departure_date:
            raise ValueError("Die Abreise darf nicht vor der Anreise liegen.")
        if not data.total_gross.is_finite() or data.total_gross < 0:
            raise ValueError("Der Gesamtpreis darf nicht negativ sein.")
        if data.guest_count < 1:
            raise ValueError("Die Gästezahl muss mindestens 1 betragen.")

        apartment = session.get(Apartment, data.apartment_id)
        current_apartment_id = current.apartment_id if current is not None else None
        if apartment is None or (not apartment.is_active and apartment.id != current_apartment_id):
            raise ValueError("Bitte eine aktive Unterkunft auswählen.")
        if data.guest_count > apartment.max_guests:
            raise ValueError(
                f"Die Unterkunft ist für höchstens {apartment.max_guests} Gäste ausgelegt."
            )

        customer = session.get(Customer, data.customer_id)
        current_customer_id = current.customer_id if current is not None else None
        if customer is None or (not customer.is_active and customer.id != current_customer_id):
            raise ValueError("Bitte einen aktiven Kunden auswählen.")

    @staticmethod
    def _add_audit(
        session: Session,
        *,
        action: str,
        booking: Booking,
        summary: str,
        changes: dict,
    ) -> None:
        session.add(
            AuditEvent(
                category="booking",
                action=action,
                entity_type="booking",
                entity_id=booking.id,
                summary=summary,
                changes_json=json.dumps(changes, ensure_ascii=False, default=str),
                app_version=__version__,
            )
        )
