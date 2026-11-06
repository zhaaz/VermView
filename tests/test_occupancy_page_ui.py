from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.ui.booking_dialog import BookingDialog
from vermview.ui.booking_page import BookingPage
from vermview.ui.calendar_settings import CalendarPreferences, CalendarSettingsDialog
from vermview.ui.occupancy_page import (
    CALENDAR_BAR_COLOR_ROLE,
    CALENDAR_SEGMENT_ROLE,
    CALENDAR_STATUS_ROLE,
    CalendarBarDelegate,
    OccupancyPage,
)


def test_calendar_keeps_colored_accommodations_separate_and_supports_date_jump(
    tmp_path: Path,
) -> None:
    app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-ui"
    create_demo_data(data_dir, comprehensive=True)
    page = OccupancyPage(
        make_session_factory(create_database_engine(data_dir / "data" / "vermview.db"))
    )
    page.resize(1000, 650)
    page.show()
    app.processEvents()

    assert page.accommodation_table.columnCount() == 1
    assert page.accommodation_table.rowCount() == 20
    assert page.accommodation_table.item(0, 0).background().color().isValid()
    row_color = page.accommodation_table.item(0, 0).background().color()
    expected_background = QColor(
        round(255 + (row_color.red() - 255) * 0.2),
        round(255 + (row_color.green() - 255) * 0.2),
        round(255 + (row_color.blue() - 255) * 0.2),
    )
    free_item = next(
        page.calendar.item(0, column)
        for column in range(page.calendar.columnCount())
        if page.calendar.item(0, column).data(Qt.ItemDataRole.UserRole)[0] == "empty"
        and page.calendar.item(0, column).data(Qt.ItemDataRole.UserRole)[2].weekday() < 5
        and page.calendar.item(0, column).data(Qt.ItemDataRole.UserRole)[2] != date.today()
    )
    assert free_item.background().color() == expected_background
    assert (
        page.accommodation_table.verticalScrollBar().maximum()
        == page.calendar.verticalScrollBar().maximum()
    )

    page.period.setCurrentIndex(page.period.findData(1095))
    page.jump_date.setDate(QDate(2028, 5, 1))
    page._jump_to_date()

    assert page.calendar.columnCount() == 2190
    assert "2028" in page.period_label.text()


def test_calendar_settings_dialog_returns_custom_preferences() -> None:
    _app = QApplication.instance() or QApplication([])
    dialog = CalendarSettingsDialog(CalendarPreferences())
    dialog.show_week_numbers.setChecked(False)
    dialog.show_years.setChecked(True)
    dialog.day_width.setCurrentIndex(dialog.day_width.findData(72))
    dialog.offer_transparency.setValue(45)
    dialog.hide_completed.setChecked(True)

    preferences = dialog.preferences()

    assert not preferences.show_week_numbers
    assert preferences.show_years
    assert preferences.day_width == 72
    assert preferences.offer_transparency == 45
    assert preferences.hide_completed


def test_calendar_draws_each_booking_as_one_spanned_bar(tmp_path: Path) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-half-cells"
    create_demo_data(data_dir, comprehensive=True)
    page = OccupancyPage(
        make_session_factory(create_database_engine(data_dir / "data" / "vermview.db"))
    )

    booking_cells = [
        (row, column, page.calendar.item(row, column))
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
        if page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
    ]
    row, column, booking_item = next(
        cell for cell in booking_cells if cell[2].data(CALENDAR_SEGMENT_ROLE) == "both"
    )

    assert booking_item.text().startswith("V-")
    assert page.calendar.columnSpan(row, column) > 1
    assert isinstance(page.calendar.itemDelegate(), CalendarBarDelegate)
    assert all(
        isinstance(item.data(CALENDAR_BAR_COLOR_ROLE), QColor)
        for _row, _column, item in booking_cells
    )


def test_offer_uses_35_percent_transparency(tmp_path: Path) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-offer-color"
    create_demo_data(data_dir, comprehensive=True)
    page = OccupancyPage(
        make_session_factory(create_database_engine(data_dir / "data" / "vermview.db"))
    )
    page.period.setCurrentIndex(page.period.findData(42))

    offer_item = next(
        page.calendar.item(row, column)
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
        if page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
        and page.booking_service.get_booking(
            page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[1]
        ).status
        == "offer"
    )
    offer_color = offer_item.data(CALENDAR_BAR_COLOR_ROLE)

    assert offer_color.alpha() == 166
    assert offer_item.data(CALENDAR_STATUS_ROLE) == "offer"


def test_adjacent_bookings_share_changeover_day_without_overlapping(tmp_path: Path) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-changeover"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_ids = list(session.scalars(select(Customer.id).order_by(Customer.id)))
    service = BookingService(session_factory)
    for status, customer_id, arrival, departure in (
        ("booked", customer_ids[0], date(2027, 1, 3), date(2027, 1, 5)),
        ("reserved", customer_ids[1], date(2027, 1, 5), date(2027, 1, 7)),
    ):
        service.create_booking(
            BookingData(
                apartment_id=apartment_id,
                customer_id=customer_id,
                status=status,
                arrival_date=arrival,
                departure_date=departure,
                total_gross=Decimal("300.00"),
                guest_name=None,
                guest_count=1,
                notes=None,
            )
        )

    page = OccupancyPage(session_factory)
    page._calendar_start = date(2027, 1, 3)
    page._refresh_calendar()
    booking_cells = [
        (row, column, page.calendar.item(row, column))
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
        if page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
    ]
    booking_cells.sort(key=lambda entry: entry[1])
    first_row, first_column, first_item = booking_cells[0]
    _second_row, second_column, second_item = booking_cells[1]

    assert first_column + page.calendar.columnSpan(first_row, first_column) == second_column
    assert first_item.data(CALENDAR_BAR_COLOR_ROLE).alpha() == 255
    assert second_item.data(CALENDAR_BAR_COLOR_ROLE).alpha() == 166


def test_past_booking_is_displayed_as_completed(tmp_path: Path) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-completed"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    today = date.today()
    BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartment_id,
            customer_id=customer_id,
            status="booked",
            arrival_date=today - timedelta(days=3),
            departure_date=today - timedelta(days=1),
            total_gross=Decimal("300.00"),
            guest_name=None,
            guest_count=1,
            notes=None,
        )
    )

    page = OccupancyPage(session_factory)
    page._calendar_start = today - timedelta(days=5)
    page._refresh_calendar()
    booking_item = next(
        page.calendar.item(row, column)
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
        if page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
    )

    assert booking_item.data(CALENDAR_STATUS_ROLE) == "completed"
    assert booking_item.data(CALENDAR_BAR_COLOR_ROLE).alpha() == 102
    assert booking_item.data(CALENDAR_BAR_COLOR_ROLE).name() == "#64748b"

    page.calendar_preferences = replace(
        page.calendar_preferences,
        hide_completed=True,
        day_width=72,
    )
    page.calendar_header.set_preferences(page.calendar_preferences)
    page._refresh_calendar()

    assert page.calendar.columnWidth(0) == 36
    assert not any(
        page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
    )


def test_double_clicking_free_calendar_cell_prefills_new_booking(
    tmp_path: Path, monkeypatch
) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-new-booking"
    create_demo_data(data_dir, comprehensive=True)
    page = OccupancyPage(
        make_session_factory(create_database_engine(data_dir / "data" / "vermview.db"))
    )
    page.jump_date.setDate(QDate(2028, 5, 1))
    page._jump_to_date()
    item = next(
        page.calendar.item(0, column)
        for column in range(page.calendar.columnCount())
        if page.calendar.item(0, column).data(Qt.ItemDataRole.UserRole)[0] == "empty"
    )
    item_data = item.data(Qt.ItemDataRole.UserRole)
    captured = {}

    dialog = BookingDialog(
        page.session_factory,
        page.apartment_service.list_apartments(),
        page.customer_service.list_customers(),
        initial_apartment_id=item_data[1],
        initial_arrival_date=item_data[2],
        initial_departure_date=item_data[2] + timedelta(days=1),
    )
    assert dialog.apartment.currentData() == item_data[1]
    assert dialog.arrival_date.date().toPython() == item_data[2]
    assert dialog.departure_date.date().toPython() == item_data[2] + timedelta(days=1)
    assert dialog.width() == 984

    class FakeBookingDialog:
        class DialogCode:
            Accepted = 1

        def __init__(self, *args, **kwargs) -> None:
            captured["args"] = args
            captured.update(kwargs)

        def exec(self) -> int:
            return 0

    monkeypatch.setattr("vermview.ui.occupancy_page.BookingDialog", FakeBookingDialog)

    page._open_calendar_item(item)

    assert captured["initial_apartment_id"] == item_data[1]
    assert captured["initial_arrival_date"] == item_data[2]
    assert captured["initial_departure_date"] == item_data[2] + timedelta(days=1)

    booking_item = next(
        page.calendar.item(row, column)
        for row in range(page.calendar.rowCount())
        for column in range(page.calendar.columnCount())
        if page.calendar.item(row, column).data(Qt.ItemDataRole.UserRole)[0] == "booking"
    )
    booking_id = booking_item.data(Qt.ItemDataRole.UserRole)[1]
    captured.clear()

    page._open_calendar_item(booking_item)

    assert captured["args"][3].id == booking_id


def test_double_clicking_accommodation_opens_its_settings(
    tmp_path: Path, monkeypatch
) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "calendar-apartment-settings"
    create_demo_data(data_dir)
    page = OccupancyPage(
        make_session_factory(create_database_engine(data_dir / "data" / "vermview.db"))
    )
    item = page.accommodation_table.item(0, 0)
    apartment_id = item.data(Qt.ItemDataRole.UserRole)[1]
    captured = {}

    class FakeApartmentDialog:
        class DialogCode:
            Accepted = 1

        def __init__(self, *args, **kwargs) -> None:
            captured["args"] = args
            captured.update(kwargs)

        def exec(self) -> int:
            return 0

    monkeypatch.setattr("vermview.ui.occupancy_page.ApartmentDialog", FakeApartmentDialog)

    page._open_apartment(item)

    assert captured["args"][3].id == apartment_id


def test_expired_reservation_is_reported_without_automatic_cancellation(tmp_path: Path) -> None:
    _app = QApplication.instance() or QApplication([])
    data_dir = tmp_path / "expired-reservation"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    reservation = BookingService(session_factory).create_booking(
        BookingData(
            apartment_id=apartment_id,
            customer_id=customer_id,
            status="reserved",
            arrival_date=date.today() + timedelta(days=5),
            departure_date=date.today() + timedelta(days=7),
            total_gross=Decimal("300.00"),
            guest_name=None,
            guest_count=1,
            notes=None,
            reservation_expires_at=datetime.now() - timedelta(days=1),
        )
    )

    page = BookingPage(session_factory)

    assert page.expired_reservations.isVisibleTo(page)
    assert reservation.booking_number in page.expired_reservations.text()
    assert BookingService(session_factory).get_booking(reservation.id).status == "reserved"
