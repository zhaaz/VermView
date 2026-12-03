from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.dashboard_service import DashboardService


def test_dashboard_summarizes_daily_work_and_backup(tmp_path) -> None:
    root = tmp_path / "dashboard"
    create_demo_data(root)
    database_path = root / "data" / "vermview.db"
    session_factory = make_session_factory(create_database_engine(database_path))
    today = date(2031, 6, 12)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartment_id,
            customer_id=customer_id,
            status="booked",
            source="direct",
            arrival_date=today,
            departure_date=today + timedelta(days=2),
            total_gross=Decimal("240.00"),
            guest_name="Test Gast",
            guest_count=1,
            notes=None,
        )
    )
    backups = root / "backups"
    backups.mkdir()
    (backups / "automatisch-test.vvbackup").write_bytes(b"backup")

    summary = DashboardService(session_factory, backups).summary(
        today=today, now=datetime(2031, 6, 12, 12, tzinfo=UTC)
    )

    assert len(summary.arrivals) == 1
    assert summary.arrivals[0].guest == "Test Gast"
    assert summary.occupied_apartments == 1
    assert summary.free_apartments == summary.active_apartments - 1
    assert summary.latest_backup is not None
