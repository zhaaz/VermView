from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.demo_data import create_demo_data
from vermview.ui.main_window import PAGES, MainWindow


@pytest.mark.parametrize("with_demo_data", [False, True])
def test_main_window_refreshes_every_page_at_laptop_size(tmp_path, with_demo_data: bool) -> None:
    app = QApplication.instance() or QApplication([])
    data_root = tmp_path / ("demo" if with_demo_data else "blank")
    database_path = data_root / "data" / "vermview.db"
    if with_demo_data:
        create_demo_data(data_root)
    else:
        run_migrations(database_path)
    engine = create_database_engine(database_path)
    window = MainWindow(database_path, make_session_factory(engine))
    window.resize(1050, 680)
    window.show()
    app.processEvents()

    assert window.pages.count() == len(PAGES)
    assert window.size().width() >= 1050
    assert window.size().height() >= 680
    for index in range(len(PAGES)):
        window._show_page(index)
        app.processEvents()
        assert window.pages.currentIndex() == index

    window.close()
    engine.dispose()
