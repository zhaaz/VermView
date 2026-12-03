from datetime import date, timedelta
from decimal import Decimal

import pytest
from PySide6.QtCore import QDate, QPoint, Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QWidget
from sqlalchemy import func, select

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Booking, CalendarCategory, Customer
from vermview.services.block_service import BlockData, BlockService
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.calendar_test_data_service import load_calendar_test_package
from vermview.services.german_holidays import nationwide_german_holidays
from vermview.services.occupancy_service import OccupancyService
from vermview.ui.calendar_v2 import (
    DAY_WIDTH,
    HEADER_HEIGHT,
    LABEL_WIDTH,
    ROW_HEIGHT,
    CalendarCanvas,
    CalendarV2Page,
    PannableScrollArea,
)


def test_booking_can_be_rescheduled_and_split_between_apartments(tmp_path) -> None:
    data_dir = tmp_path / "calendar-v2-split"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartments = list(session.scalars(select(Apartment).order_by(Apartment.id)))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    service = BookingService(session_factory)
    booking = service.create_booking(
        BookingData(
            apartment_id=apartments[0].id,
            customer_id=customer_id,
            status="booked",
            source="booking_com",
            arrival_date=date(2030, 2, 1),
            departure_date=date(2030, 2, 11),
            total_gross=Decimal("1000.00"),
            guest_name=None,
            guest_count=2,
            notes=None,
        )
    )

    service.reschedule_booking(
        booking.id,
        apartment_id=apartments[0].id,
        arrival_date=date(2030, 2, 2),
        departure_date=date(2030, 2, 12),
    )
    first, second = service.split_booking(
        booking.id,
        split_date=date(2030, 2, 7),
        second_apartment_id=apartments[1].id,
    )

    assert first.departure_date == second.arrival_date == date(2030, 2, 7)
    assert first.apartment_id == apartments[0].id
    assert second.apartment_id == apartments[1].id
    assert first.split_group == second.split_group
    assert first.source == second.source == "booking_com"
    assert first.total_gross + second.total_gross == Decimal("1000.00")
    assert first.billable_nights == second.billable_nights == 5


def test_test_package_only_loads_into_empty_project_and_v2_page_starts(tmp_path) -> None:
    database_path = tmp_path / "calendar-test-package" / "data" / "vermview.db"
    run_migrations(database_path)
    session_factory = make_session_factory(create_database_engine(database_path))

    assert load_calendar_test_package(session_factory) == 6
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Apartment)) == 4
        assert session.scalar(select(func.count()).select_from(Customer)) == 3
        assert session.scalar(select(func.count()).select_from(Booking)) == 6
        assert session.scalar(select(func.count()).select_from(CalendarCategory)) == 6
        apartment_id = session.scalar(
            select(Apartment.id).where(Apartment.code == "A-04")
        )
        cleaning_id = session.scalar(
            select(CalendarCategory.id).where(CalendarCategory.name == "Reinigung")
        )
    BlockService(session_factory).create_block(
        BlockData(
            apartment_id=apartment_id,
            start_date=date(2031, 1, 10),
            end_date=date(2031, 1, 10),
            reason="cleaning",
            notes=None,
            category_id=cleaning_id,
        )
    )
    with pytest.raises(ValueError, match="leeres Projekt"):
        load_calendar_test_package(session_factory)

    app = QApplication.instance() or QApplication([])
    assert app is not None
    page = CalendarV2Page(session_factory)
    assert page.canvas.data.apartments
    assert page.canvas.data.bookings
    assert page.period.currentData() == 365
    assert page.period.findData(730) >= 0
    assert page.canvas.sizeHint().height() == (
        HEADER_HEIGHT + len(page.canvas.data.apartments) * ROW_HEIGHT
    )
    page.resize(900, 500)
    page.show()
    page._calendar_start = date(date.today().year, 1, 1)
    page.refresh()
    page._go_today()
    app.processEvents()
    assert page.canvas.start_date == date(date.today().year, 1, 1)
    expected_scroll = (date.today() - page.canvas.start_date).days * DAY_WIDTH
    assert page.scroll.horizontalScrollBar().value() == expected_scroll


def test_nationwide_holidays_include_movable_and_fixed_days() -> None:
    holidays = nationwide_german_holidays(2027)
    assert holidays[date(2027, 1, 1)] == "Neujahr"
    assert holidays[date(2027, 3, 26)] == "Karfreitag"
    assert holidays[date(2027, 5, 6)] == "Christi Himmelfahrt"
    assert holidays[date(2027, 12, 25)] == "1. Weihnachtstag"


def test_dragging_empty_range_emits_creation_only_once(tmp_path) -> None:
    database_path = tmp_path / "calendar-range" / "data" / "vermview.db"
    run_migrations(database_path)
    session_factory = make_session_factory(create_database_engine(database_path))
    load_calendar_test_package(session_factory)
    app = QApplication.instance() or QApplication([])
    start = date.today()
    data = OccupancyService(session_factory).calendar_data(
        start_date=start, end_date=start.replace(year=start.year + 1)
    )
    canvas = CalendarCanvas()
    canvas.set_calendar(start, 42, data, show_cancelled=False)
    canvas.show()
    app.processEvents()
    spy = QSignalSpy(canvas.range_selected)
    first = QPoint(LABEL_WIDTH + DAY_WIDTH * 24 + 10, HEADER_HEIGHT + 10)
    last = QPoint(LABEL_WIDTH + DAY_WIDTH * 26 + 10, HEADER_HEIGHT + 10)

    QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=first)
    QTest.mouseMove(canvas, last, delay=10)
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=last)
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=last)

    assert spy.count() == 1


def test_middle_mouse_drag_scrolls_calendar_horizontally() -> None:
    app = QApplication.instance() or QApplication([])
    area = PannableScrollArea()
    content = QWidget()
    content.setMinimumSize(2000, 200)
    area.setWidget(content)
    area.resize(500, 220)
    area.show()
    app.processEvents()
    area.horizontalScrollBar().setValue(300)

    QTest.mousePress(
        area.viewport(), Qt.MouseButton.MiddleButton, pos=QPoint(250, 80)
    )
    QTest.mouseMove(area.viewport(), QPoint(150, 80), delay=10)
    QTest.mouseRelease(
        area.viewport(), Qt.MouseButton.MiddleButton, pos=QPoint(150, 80)
    )

    assert area.horizontalScrollBar().value() > 300


def test_calendar_navigation_shifts_and_jumps_to_date(tmp_path) -> None:
    database_path = tmp_path / "calendar-navigation" / "data" / "vermview.db"
    run_migrations(database_path)
    session_factory = make_session_factory(create_database_engine(database_path))
    app = QApplication.instance() or QApplication([])
    page = CalendarV2Page(session_factory)
    page.resize(900, 500)
    page.show()
    app.processEvents()

    original_start = page._calendar_start
    page._shift_period(7)
    assert page._calendar_start == original_start + timedelta(days=7)

    target = date(2032, 8, 17)
    page.jump_date.setDate(QDate(target.year, target.month, target.day))
    page._jump_to_selected_date()
    app.processEvents()
    assert page.canvas.start_date == date(2032, 1, 1)
    assert page.scroll.horizontalScrollBar().value() == (
        target - page.canvas.start_date
    ).days * DAY_WIDTH
