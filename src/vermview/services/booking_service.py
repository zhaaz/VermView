from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import Apartment, AuditEvent, Booking, Customer, Offer
from vermview.models.invoice import invoice_bookings
from vermview.services.availability_service import ensure_booking_available
from vermview.services.number_sequence_service import next_number

CREATABLE_STATUSES = ("offer", "reserved", "booked")
STATUS_TRANSITIONS = {
    "offer": ("offer", "reserved", "booked", "cancelled"),
    "reserved": ("offer", "reserved", "booked", "cancelled"),
    "booked": ("offer", "booked", "completed", "cancelled"),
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
    source: str = "direct"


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
                session.scalar(select(invoice_bookings.c.invoice_id).where(invoice_bookings.c.booking_id == booking_id))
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

    def restore_created_booking(
        self,
        booking_id: int,
        booking_number: str,
        data: BookingData,
    ) -> Booking:
        with self._session_factory.begin() as session:
            if session.get(Booking, booking_id) is not None:
                raise ValueError("Die ursprüngliche Vorgangs-ID ist bereits wieder belegt.")
            if session.scalar(
                select(Booking.id).where(Booking.booking_number == booking_number)
            ) is not None:
                raise ValueError("Die ursprüngliche Vorgangsnummer ist bereits wieder belegt.")
            self._validate(session, data)
            ensure_booking_available(
                session,
                apartment_id=data.apartment_id,
                start_date=data.arrival_date,
                end_date=data.departure_date,
                status=data.status,
            )
            booking = Booking(
                id=booking_id,
                booking_number=booking_number,
                payment_status="open",
                payment_date=None,
                **self._booking_values(data),
            )
            session.add(booking)
            session.flush()
            self._add_audit(
                session,
                action="restored",
                booking=booking,
                summary=f"Vorgang {booking.booking_number} wiederhergestellt",
                changes=asdict(data),
            )
            return booking

    def update_booking(self, booking_id: int, data: BookingData) -> Booking:
        return self._update_booking(booking_id, data, allow_status_restore=False)

    def restore_booking(self, booking_id: int, data: BookingData) -> Booking:
        return self._update_booking(booking_id, data, allow_status_restore=True)

    def _update_booking(
        self,
        booking_id: int,
        data: BookingData,
        *,
        allow_status_restore: bool,
    ) -> Booking:
        with self._session_factory.begin() as session:
            booking = session.get(Booking, booking_id)
            if booking is None:
                raise LookupError("Der Vorgang wurde nicht gefunden.")
            self._ensure_not_invoiced(session, booking_id)
            self._validate(
                session,
                data,
                current=booking,
                allow_status_restore=allow_status_restore,
            )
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
                    action="restored" if allow_status_restore else "updated",
                    booking=booking,
                    summary=f"Vorgang {booking.booking_number} geändert",
                    changes=changes,
                )
            return booking

    def reschedule_booking(
        self,
        booking_id: int,
        *,
        apartment_id: int,
        arrival_date: date,
        departure_date: date,
    ) -> Booking:
        booking = self.get_booking(booking_id)
        if booking is None:
            raise LookupError("Der Vorgang wurde nicht gefunden.")
        data = self.data_from_booking(
            booking,
            apartment_id=apartment_id,
            arrival_date=arrival_date,
            departure_date=departure_date,
        )
        return self.update_booking(booking_id, data)

    def split_booking(
        self,
        booking_id: int,
        *,
        split_date: date,
        second_apartment_id: int,
    ) -> tuple[Booking, Booking]:
        with self._session_factory.begin() as session:
            booking = session.get(Booking, booking_id)
            if booking is None:
                raise LookupError("Der Vorgang wurde nicht gefunden.")
            if booking.booking_number.startswith("LG-R-"):
                raise ValueError("Bereits in Lodgit abgerechnet. Teilen nicht erlaubt.")
            self._ensure_not_invoiced(session, booking_id)
            if session.scalar(select(Offer.id).where(Offer.booking_id == booking_id)) is not None:
                raise ValueError(
                    "Ein Vorgang mit einem bereits erstellten Angebot kann nicht geteilt werden."
                )
            if not booking.arrival_date < split_date < booking.departure_date:
                raise ValueError("Das Teildatum muss innerhalb des Aufenthalts liegen.")
            second_apartment = session.get(Apartment, second_apartment_id)
            if second_apartment is None or not second_apartment.is_active:
                raise ValueError("Bitte eine aktive Unterkunft für den zweiten Teil auswählen.")
            if booking.guest_count > second_apartment.max_guests:
                raise ValueError(
                    f"Die zweite Unterkunft ist für höchstens "
                    f"{second_apartment.max_guests} Gäste ausgelegt."
                )
            ensure_booking_available(
                session,
                apartment_id=second_apartment_id,
                start_date=split_date,
                end_date=booking.departure_date,
                status=booking.status,
                exclude_booking_id=booking.id,
            )

            original_departure = booking.departure_date
            original_total = booking.total_gross
            total_nights = (original_departure - booking.arrival_date).days
            first_nights = (split_date - booking.arrival_date).days
            first_total = (
                original_total * Decimal(first_nights) / Decimal(total_nights)
            ).quantize(Decimal("0.01"))
            second_total = original_total - first_total
            group = booking.split_group or str(uuid4())

            booking.departure_date = split_date
            booking.billable_nights = first_nights
            booking.total_gross = first_total
            booking.total_net = first_total
            booking.split_group = group
            second = Booking(
                booking_number=next_number(session, sequence_name="booking", prefix="V", width=4),
                apartment_id=second_apartment_id,
                customer_id=booking.customer_id,
                status=booking.status,
                source=booking.source,
                split_group=group,
                arrival_date=split_date,
                departure_date=original_departure,
                total_net=second_total,
                tax_rate=booking.tax_rate,
                total_gross=second_total,
                guest_name=booking.guest_name,
                guest_count=booking.guest_count,
                billable_nights=(original_departure - split_date).days,
                reservation_expires_at=None,
                payment_status=booking.payment_status,
                payment_date=booking.payment_date,
                notes=booking.notes,
            )
            session.add(second)
            session.flush()
            self._add_audit(
                session,
                action="split",
                booking=booking,
                summary=f"Vorgang {booking.booking_number} am {split_date:%d.%m.%Y} geteilt",
                changes={"second_booking_id": second.id, "split_group": group},
            )
            self._add_audit(
                session,
                action="created_by_split",
                booking=second,
                summary=f"Vorgang {second.booking_number} durch Teilung angelegt",
                changes={"first_booking_id": booking.id, "split_group": group},
            )
            return booking, second

    def merge_split_booking(
        self,
        first_booking_id: int,
        second_booking_id: int,
        *,
        original_data: BookingData,
        original_split_group: str | None,
    ) -> Booking:
        with self._session_factory.begin() as session:
            first = session.get(Booking, first_booking_id)
            second = session.get(Booking, second_booking_id)
            if first is None or second is None:
                raise LookupError("Die geteilten Vorgänge wurden nicht vollständig gefunden.")
            if first.split_group is None or first.split_group != second.split_group:
                raise ValueError("Die Vorgänge gehören nicht mehr zu derselben Teilung.")
            self._ensure_not_invoiced(session, first.id)
            self._ensure_not_invoiced(session, second.id)
            for booking_id in (first.id, second.id):
                if session.scalar(
                    select(Offer.id).where(Offer.booking_id == booking_id)
                ) is not None:
                    raise ValueError(
                        "Eine Teilung mit bereits erstelltem Angebot kann nicht "
                        "rückgängig gemacht werden."
                    )
            session.delete(second)
            session.flush()
            self._validate(
                session,
                original_data,
                current=first,
                allow_status_restore=True,
            )
            ensure_booking_available(
                session,
                apartment_id=original_data.apartment_id,
                start_date=original_data.arrival_date,
                end_date=original_data.departure_date,
                status=original_data.status,
                exclude_booking_id=first.id,
            )
            for field, value in self._booking_values(original_data).items():
                setattr(first, field, value)
            first.split_group = original_split_group
            self._add_audit(
                session,
                action="split_undone",
                booking=first,
                summary=f"Teilung von Vorgang {first.booking_number} rückgängig gemacht",
                changes={"removed_booking_id": second_booking_id},
            )
            return first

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
        if session.scalar(select(invoice_bookings.c.invoice_id).where(invoice_bookings.c.booking_id == booking_id)) is not None:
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
    def data_from_booking(booking: Booking, **changes: object) -> BookingData:
        values: dict[str, object] = {
            "apartment_id": booking.apartment_id,
            "customer_id": booking.customer_id,
            "status": booking.status,
            "arrival_date": booking.arrival_date,
            "departure_date": booking.departure_date,
            "total_gross": booking.total_gross,
            "guest_name": booking.guest_name,
            "guest_count": booking.guest_count,
            "notes": booking.notes,
            "reservation_expires_at": booking.reservation_expires_at,
            "source": booking.source,
        }
        values.update(changes)
        return BookingData(**values)  # type: ignore[arg-type]

    @staticmethod
    def _validate(
        session: Session,
        data: BookingData,
        *,
        current: Booking | None = None,
        allow_status_restore: bool = False,
    ) -> None:
        if current is None:
            if data.status not in CREATABLE_STATUSES:
                raise ValueError("Bitte einen gültigen Vorgangsstatus auswählen.")
        elif (
            not allow_status_restore
            and data.status not in STATUS_TRANSITIONS.get(current.status, (current.status,))
        ):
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
        if data.source not in ("direct", "booking_com"):
            raise ValueError("Bitte eine gültige Buchungsquelle auswählen.")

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
