from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, AuditEvent, Booking, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.customer_service import CustomerService


def booking_data(
    *,
    apartment_id: int,
    customer_id: int,
    status: str = "offer",
    arrival_date: date = date(2026, 12, 3),
    departure_date: date = date(2026, 12, 5),
    total_gross: Decimal = Decimal("300.00"),
    guest_name: str | None = "Anna Becker",
    guest_count: int = 2,
    notes: str | None = None,
) -> BookingData:
    return BookingData(
        apartment_id=apartment_id,
        customer_id=customer_id,
        status=status,
        arrival_date=arrival_date,
        departure_date=departure_date,
        total_gross=total_gross,
        guest_name=guest_name,
        guest_count=guest_count,
        notes=notes,
    )


def test_booking_service_creates_updates_deletes_lists_and_audits_bookings(tmp_path) -> None:
    data_dir = tmp_path / "booking-service"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BookingService(session_factory)

    with session_factory() as session:
        apartment_ids = list(session.scalars(select(Apartment.id).order_by(Apartment.id)))
        customer_ids = list(session.scalars(select(Customer.id).order_by(Customer.id)))

    first = service.create_booking(
        booking_data(apartment_id=apartment_ids[0], customer_id=customer_ids[0])
    )
    second = service.create_booking(
        booking_data(
            apartment_id=apartment_ids[1],
            customer_id=customer_ids[1],
            status="booked",
            arrival_date=date(2027, 1, 10),
            departure_date=date(2027, 1, 15),
            total_gross=Decimal("725.50"),
            guest_name=None,
            guest_count=1,
        )
    )

    assert first.booking_number == "V-0001"
    assert second.booking_number == "V-0002"
    assert first.billable_nights == 2
    assert first.total_net == Decimal("300.00")
    assert first.tax_rate == Decimal("0.00")

    with session_factory.begin() as session:
        stored = session.get(Booking, first.id)
        assert stored is not None
        stored.payment_status = "partial"
        stored.payment_date = date(2026, 11, 30)

    updated_data = booking_data(
        apartment_id=apartment_ids[0],
        customer_id=customer_ids[0],
        status="reserved",
        total_gross=Decimal("325.00"),
        notes="Telefonisch bestätigt",
    )
    service.update_booking(first.id, updated_data)
    updated = service.get_booking(first.id)
    assert updated is not None
    assert updated.booking_number == "V-0001"
    assert updated.status == "reserved"
    assert updated.total_gross == Decimal("325.00")
    assert updated.notes == "Telefonisch bestätigt"
    assert updated.payment_status == "partial"
    assert updated.payment_date == date(2026, 11, 30)

    service.delete_booking(first.id)
    assert service.get_booking(first.id) is None
    assert [item.booking_number for item in service.list_bookings()] == ["V-0002"]
    with session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.category == "booking")
                .order_by(AuditEvent.id)
            )
        )
    assert actions == ["created", "created", "updated", "deleted"]

    replacement = service.create_booking(
        booking_data(
            apartment_id=apartment_ids[0],
            customer_id=customer_ids[0],
            arrival_date=date(2027, 2, 1),
            departure_date=date(2027, 2, 3),
        )
    )
    assert replacement.booking_number == "V-0003"


def test_booking_service_validates_inputs_and_allows_existing_archived_assignment(
    tmp_path,
) -> None:
    data_dir = tmp_path / "booking-validation"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BookingService(session_factory)
    with session_factory() as session:
        apartment_ids = list(session.scalars(select(Apartment.id).order_by(Apartment.id)))
        customer_ids = list(session.scalars(select(Customer.id).order_by(Customer.id)))

    data = booking_data(apartment_id=apartment_ids[0], customer_id=customer_ids[0])
    booking = service.create_booking(data)
    CustomerService(session_factory).archive_customer(customer_ids[0])

    service.update_booking(booking.id, replace(data, notes="Bearbeitung bleibt möglich"))
    with pytest.raises(ValueError, match="aktiven Kunden"):
        service.create_booking(data)
    with pytest.raises(ValueError, match="Abreise"):
        service.create_booking(
            booking_data(
                apartment_id=apartment_ids[0],
                customer_id=customer_ids[1],
                arrival_date=date(2026, 12, 6),
                departure_date=date(2026, 12, 5),
            )
        )
    with pytest.raises(ValueError, match="Vorgangsstatus"):
        service.create_booking(
            booking_data(
                apartment_id=apartment_ids[0],
                customer_id=customer_ids[1],
                status="completed",
            )
        )
    with pytest.raises(ValueError, match="Gesamtpreis"):
        service.create_booking(
            booking_data(
                apartment_id=apartment_ids[0],
                customer_id=customer_ids[1],
                total_gross=Decimal("-0.01"),
            )
        )
    with pytest.raises(ValueError, match="höchstens 2 Gäste"):
        service.create_booking(
            booking_data(
                apartment_id=apartment_ids[0],
                customer_id=customer_ids[1],
                guest_count=3,
            )
        )


def test_booking_status_flow_is_controlled_and_recorded(tmp_path) -> None:
    data_dir = tmp_path / "booking-status-flow"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BookingService(session_factory)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))

    original = booking_data(apartment_id=apartment_id, customer_id=customer_id)
    booking = service.create_booking(original)
    for status in ("booked", "cancelled", "booked", "completed"):
        service.update_booking(booking.id, replace(original, status=status))
        original = replace(original, status=status)

    assert service.get_booking(booking.id).status == "completed"
    with pytest.raises(ValueError, match="Statuswechsel"):
        service.update_booking(booking.id, replace(original, status="reserved"))

    history = service.list_history(booking.id)
    assert [event.action for event in history] == [
        "updated",
        "updated",
        "updated",
        "updated",
        "created",
    ]
    assert '"new": "completed"' in history[0].changes_json


def test_cancelling_a_booking_releases_its_period(tmp_path) -> None:
    data_dir = tmp_path / "booking-cancellation"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BookingService(session_factory)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_ids = list(session.scalars(select(Customer.id).order_by(Customer.id)))

    first_data = booking_data(
        apartment_id=apartment_id,
        customer_id=customer_ids[0],
        status="booked",
    )
    first = service.create_booking(first_data)
    service.update_booking(first.id, replace(first_data, status="cancelled"))
    replacement = service.create_booking(
        replace(first_data, customer_id=customer_ids[1], status="reserved")
    )

    assert replacement.id != first.id
    with pytest.raises(ValueError, match="V-0002"):
        service.update_booking(first.id, first_data)

    replacement_data = replace(first_data, customer_id=customer_ids[1], status="cancelled")
    service.update_booking(replacement.id, replacement_data)
    reactivated = service.update_booking(first.id, first_data)
    assert reactivated.status == "booked"


def test_reservation_deadline_is_optional_and_persisted(tmp_path) -> None:
    data_dir = tmp_path / "booking-deadline"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BookingService(session_factory)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    deadline = datetime.now() + timedelta(days=3)

    booking = service.create_booking(
        booking_data(
            apartment_id=apartment_id,
            customer_id=customer_id,
            status="reserved",
            notes=None,
        )
    )
    service.update_booking(
        booking.id,
        replace(
            booking_data(
                apartment_id=apartment_id,
                customer_id=customer_id,
                status="reserved",
                notes=None,
            ),
            reservation_expires_at=deadline,
        ),
    )

    stored = service.get_booking(booking.id)
    assert stored.reservation_expires_at == deadline
