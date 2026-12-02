from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QLocale, QLockFile
from PySide6.QtWidgets import QApplication, QMessageBox

from vermview.backup import automatic_backup
from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.logging_config import configure_logging
from vermview.paths import resolve_app_paths
from vermview.ui.main_window import MainWindow
from vermview.ui.styles import APP_STYLESHEET


def main() -> int:
    QLocale.setDefault(QLocale(QLocale.Language.German, QLocale.Country.Germany))
    application = QApplication(sys.argv)
    application.setApplicationName("VermView")
    application.setOrganizationName("VermView")
    application.setStyleSheet(APP_STYLESHEET)

    instance_lock: QLockFile | None = None
    try:
        paths = resolve_app_paths()
        paths.create()
        instance_lock = QLockFile(str(paths.root / ".vermview.lock"))
        if not instance_lock.tryLock(100):
            QMessageBox.information(
                None,
                "VermView läuft bereits",
                "VermView ist bereits geöffnet. Bitte verwende das vorhandene Fenster.",
            )
            return 0

        configure_logging(paths.logs)
        if paths.database.is_file():
            try:
                automatic_backup(paths.database, paths.backups / 'automatic')
            except Exception:
                logging.exception('Automatische Datensicherung fehlgeschlagen')
                QMessageBox.warning(
                    None, 'Datensicherung',
                    'Die automatische Sicherung ist fehlgeschlagen. Details stehen im Log.',
                )
        run_migrations(paths.database)
        engine = create_database_engine(paths.database)
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
        session_factory = make_session_factory(engine)
    except Exception:
        logging.exception("VermView konnte nicht gestartet werden")
        QMessageBox.critical(
            None,
            "VermView – Startfehler",
            "Die Datenbank konnte nicht vorbereitet werden. Details stehen im technischen Log.",
        )
        return 1

    try:
        window = MainWindow(paths.database, session_factory)
        window.show()
        return application.exec()
    finally:
        if instance_lock is not None:
            instance_lock.unlock()


if __name__ == "__main__":
    raise SystemExit(main())
