from datetime import date
from decimal import Decimal

from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Customer
from vermview.services.block_service import BlockData, BlockService
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.occupancy_service import OccupancyService


def test_availability_filters_by_capacity_bookings_and_blocks(tmp_path) -> None:
    data_dir = tmp_path / "occupancy"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = OccupancyService(session_factory)
    with session_factory() as session:
        apartments = {item.code: item for item in session.scalars(select(Apartment)).all()}
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))

    start = date(2027, 4, 10)
    end = date(2027, 4, 14)
    assert [
        item.code
        for item in service.find_available_apartments(start_date=start, end_date=end, guest_count=3)
    ] == ["P-01", "Z-02"]

    BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartments["Z-02"].id,
            customer_id=customer_id,
            status="reserved",
            arrival_date=start,
            departure_date=end,
            total_gross=Decimal("500.00"),
            guest_name=None,
            guest_count=3,
            notes=None,
        )
    )
    assert [
        item.code
        for item in service.find_available_apartments(start_date=start, end_date=end, guest_count=3)
    ] == ["P-01"]

    BlockService(session_factory).create_block(
        BlockData(
            apartment_id=apartments["P-01"].id,
            start_date=start,
            end_date=end,
            reason="maintenance",
            notes=None,
        )
    )
    assert service.find_available_apartments(start_date=start, end_date=end, guest_count=3) == []


def test_calendar_data_returns_overlapping_reservations(tmp_path) -> None:
    data_dir = tmp_path / "calendar"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartment_id,
            customer_id=customer_id,
            status="reserved",
            arrival_date=date(2027, 5, 5),
            departure_date=date(2027, 5, 8),
            total_gross=Decimal("300.00"),
            guest_name=None,
            guest_count=1,
            notes=None,
        )
    )

    data = OccupancyService(session_factory).calendar_data(
        start_date=date(2027, 5, 7), end_date=date(2027, 5, 20)
    )
    assert len(data.apartments) == 4
    assert [item.booking_number for item in data.bookings] == ["V-0001"]
