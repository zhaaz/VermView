from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, ApartmentBlock, Booking, Customer
from vermview.services.customer_service import CustomerService
from vermview.services.number_sequence_service import next_number
from vermview.services.property_apartment_service import ApartmentService


def test_booking_and_block_models_persist_exact_values_and_relationships(tmp_path) -> None:
    data_dir = tmp_path / "booking-models"
    create_demo_data(data_dir)
    database_path = data_dir / "data" / "vermview.db"
    session_factory = make_session_factory(create_database_engine(database_path))

    with session_factory.begin() as session:
        apartment = session.scalar(select(Apartment).order_by(Apartment.id))
        customer = session.scalar(select(Customer).order_by(Customer.id))
        assert apartment is not None
        assert customer is not None
        booking_number = next_number(session, sequence_name="booking", prefix="V", width=4)
        session.add(
            Booking(
                booking_number=booking_number,
                apartment_id=apartment.id,
                customer_id=customer.id,
                status="booked",
                arrival_date=date(2026, 12, 3),
                departure_date=date(2026, 12, 5),
                total_net=Decimal("280.37"),
                tax_rate=Decimal("7.00"),
                total_gross=Decimal("300.00"),
                guest_name="Anna Becker",
                guest_count=2,
                billable_nights=2,
                reservation_expires_at=None,
                payment_status="open",
                payment_date=None,
                notes="Künstlicher Testvorgang",
            )
        )
        session.add(
            ApartmentBlock(
                apartment_id=apartment.id,
                start_date=date(2027, 1, 10),
                end_date=date(2027, 1, 11),
                reason="maintenance",
                notes="Künstliche Testsperre",
            )
        )

    with session_factory() as session:
        booking = session.scalar(select(Booking))
        block = session.scalar(select(ApartmentBlock))
        assert booking is not None
        assert block is not None
        assert booking.booking_number == "V-0001"
        assert booking.total_net == Decimal("280.37")
        assert booking.total_gross == Decimal("300.00")
        assert booking.apartment.code == "Z-01"
        assert booking.customer.customer_number == "K-0001"
        assert block.apartment_id == booking.apartment_id
        assert block.reason == "maintenance"

    with session_factory() as session:
        transaction = session.begin()
        assert next_number(session, sequence_name="booking", prefix="V") == "V-0002"
        transaction.rollback()
    with session_factory.begin() as session:
        assert next_number(session, sequence_name="booking", prefix="V") == "V-0002"


def test_database_constraints_reject_invalid_booking_data_and_referenced_master_data(
    tmp_path,
) -> None:
    data_dir = tmp_path / "booking-constraints"
    create_demo_data(data_dir)
    database_path = data_dir / "data" / "vermview.db"
    session_factory = make_session_factory(create_database_engine(database_path))

    with pytest.raises(IntegrityError):
        with session_factory.begin() as session:
            apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
            customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
            session.add(
                Booking(
                    booking_number="V-INVALID",
                    apartment_id=apartment_id,
                    customer_id=customer_id,
                    status="booked",
                    arrival_date=date(2026, 12, 5),
                    departure_date=date(2026, 12, 3),
                    total_net=Decimal("10.00"),
                    tax_rate=Decimal("7.00"),
                    total_gross=Decimal("10.70"),
                    guest_name=None,
                    guest_count=1,
                    billable_nights=1,
                    reservation_expires_at=None,
                    payment_status="open",
                    payment_date=None,
                    notes=None,
                )
            )

    with pytest.raises(IntegrityError):
        with session_factory.begin() as session:
            apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
            session.add(
                ApartmentBlock(
                    apartment_id=apartment_id,
                    start_date=date(2027, 1, 12),
                    end_date=date(2027, 1, 10),
                    reason="maintenance",
                    notes=None,
                )
            )

    with session_factory.begin() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
        assert apartment_id is not None
        assert customer_id is not None
        session.add(
            Booking(
                booking_number=next_number(session, sequence_name="booking", prefix="V"),
                apartment_id=apartment_id,
                customer_id=customer_id,
                status="booked",
                arrival_date=date(2026, 12, 3),
                departure_date=date(2026, 12, 5),
                total_net=Decimal("100.00"),
                tax_rate=Decimal("7.00"),
                total_gross=Decimal("107.00"),
                guest_name=None,
                guest_count=1,
                billable_nights=2,
                reservation_expires_at=None,
                payment_status="open",
                payment_date=None,
                notes=None,
            )
        )

    with pytest.raises(ValueError, match="Vorgang verwendet"):
        CustomerService(session_factory).delete_customer(customer_id)
    with pytest.raises(ValueError, match="Vorgang oder einer Sperrzeit"):
        ApartmentService(session_factory).delete_apartment(apartment_id)


def test_upgrade_preserves_existing_master_data(tmp_path) -> None:
    database_path = tmp_path / "upgrade.db"
    _upgrade_to(database_path, "20261029_02")
    engine = create_database_engine(database_path)
    now = datetime.now(UTC).isoformat()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO owners "
                "(owner_number, owner_type, country, is_active, created_at, updated_at) "
                "VALUES ('E-0001', 'private', 'Deutschland', 1, :now, :now)"
            ),
            {"now": now},
        )
        connection.execute(
            text(
                "INSERT INTO customers "
                "(customer_number, customer_type, country, is_active, created_at, updated_at) "
                "VALUES ('K-0001', 'private', 'Deutschland', 1, :now, :now)"
            ),
            {"now": now},
        )
        connection.execute(
            text(
                "INSERT INTO properties "
                "(code, name, street, house_number, postal_code, city, country, is_active, "
                "created_at, updated_at) VALUES "
                "('ALT', 'Bestandsobjekt', 'Testweg', '1', '12345', 'Teststadt', "
                "'Deutschland', 1, :now, :now)"
            ),
            {"now": now},
        )
        connection.execute(
            text(
                "INSERT INTO apartments "
                "(code, name, owner_id, property_id, color, is_active, created_at, updated_at) "
                "VALUES ('ALT-01', 'Bestandsapartment', 1, 1, '#4F6BED', 1, :now, :now)"
            ),
            {"now": now},
        )

    run_migrations(database_path)

    upgraded_engine = create_database_engine(database_path)
    assert {"bookings", "apartment_blocks", "number_sequences", "offers"} <= set(
        inspect(upgraded_engine).get_table_names()
    )
    with upgraded_engine.connect() as connection:
        assert connection.scalar(text("SELECT COUNT(*) FROM owners")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM customers")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM properties")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM apartments")) == 1
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "20261202_10"
        assert connection.scalar(text("SELECT max_guests FROM apartments")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM bookings")) == 0


def _upgrade_to(database_path: Path, revision: str) -> None:
    config = Config()
    config.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[1] / "src" / "vermview" / "migrations"),
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path.as_posix()}")
    command.upgrade(config, revision)
