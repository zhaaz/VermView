from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QApplication

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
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
    assert (
        page.accommodation_table.verticalScrollBar().maximum()
        == page.calendar.verticalScrollBar().maximum()
    )

    page.period.setCurrentIndex(page.period.findData(1095))
    page.jump_date.setDate(QDate(2028, 5, 1))
    page._jump_to_date()

    assert page.calendar.columnCount() == 1095
    assert "2028" in page.period_label.text()
