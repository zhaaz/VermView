from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from vermview.database import create_database_engine, run_migrations
from vermview.logging_config import configure_logging
from vermview.paths import resolve_app_paths
from vermview.ui.main_window import MainWindow
from vermview.ui.styles import APP_STYLESHEET


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("VermView")
    application.setOrganizationName("VermView")
    application.setStyleSheet(APP_STYLESHEET)

    paths = resolve_app_paths()
    try:
        paths.create()
        configure_logging(paths.logs)
        run_migrations(paths.database)
        engine = create_database_engine(paths.database)
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    except Exception:
        logging.exception("VermView konnte nicht gestartet werden")
        QMessageBox.critical(
            None,
            "VermView – Startfehler",
            "Die Datenbank konnte nicht vorbereitet werden. Details stehen im technischen Log.",
        )
        return 1

    window = MainWindow(paths.database)
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())

