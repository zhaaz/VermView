from datetime import date
from decimal import Decimal

from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.reporting_service import ReportingService


def test_annual_report_groups_bookings_by_apartment(tmp_path) -> None:
    data_dir = tmp_path / "report"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartment = session.scalar(select(Apartment).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartment.id,
            customer_id=customer_id,
            status="booked",
            arrival_date=date(2028, 4, 10),
            departure_date=date(2028, 4, 14),
            total_gross=Decimal("500.00"),
            guest_name=None,
            guest_count=1,
            notes=None,
        )
    )

    report = ReportingService(session_factory).annual_report(2028)

    assert report.active_apartments == 4
    assert report.occupied_days == 4
    assert report.bookings == 1
    assert report.revenue == Decimal("500.00")
    row = next(item for item in report.apartments if item.code == apartment.code)
    assert row.occupied_days == 4
    assert row.revenue == Decimal("500.00")
