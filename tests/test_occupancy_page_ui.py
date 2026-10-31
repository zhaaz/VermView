from datetime import timedelta
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.ui.booking_dialog import BookingDialog
from vermview.ui.occupancy_page import OccupancyPage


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
    )
    assert free_item.background().color() == expected_background
    assert (
        page.accommodation_table.verticalScrollBar().maximum()
        == page.calendar.verticalScrollBar().maximum()
    )

    page.period.setCurrentIndex(page.period.findData(1095))
    page.jump_date.setDate(QDate(2028, 5, 1))
    page._jump_to_date()

    assert page.calendar.columnCount() == 1095
    assert "2028" in page.period_label.text()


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
