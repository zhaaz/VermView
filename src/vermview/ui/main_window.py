from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.services.undo_service import UndoManager
from vermview.ui.administration_page import AdministrationPage
from vermview.ui.apartment_page import ApartmentPage
from vermview.ui.booking_page import BookingPage
from vermview.ui.business_profile_page import BusinessProfilePage
from vermview.ui.calendar_v2 import CalendarV2Page
from vermview.ui.customer_page import CustomerPage
from vermview.ui.dashboard_page import DashboardPage
from vermview.ui.help_page import HelpPage
from vermview.ui.invoice_page import InvoicePage
from vermview.ui.reporting_page import ReportingPage
from vermview.ui.settings_page import SettingsPage

PAGES: tuple[tuple[str, str], ...] = (
    ("Dashboard", "Tagesüberblick und wichtige offene Punkte"),
    ("Kalender", "Kalenderzentrierte Buchungsverwaltung"),
    ("Vorgänge", "Angebote, Reservierungen und Buchungen"),
    ("Kunden", "Kontakt- und Rechnungsdaten"),
    ("Unterkünfte", "Wohnungen, Apartments und vermietbare Einheiten"),
    ("Stammdaten", "Eigene Angaben für Angebote und Rechnungen"),
    ("Rechnungen", "Rechnungsübersicht und PDF-Ausgabe"),
    ("Auswertungen", "Auslastung und Kennzahlen"),
    ("Einstellungen", "Darstellung und Kalendervorgaben"),
    ("Hilfe", "Arbeitsablauf und Bedienhinweise"),
    ("Verwaltung", "Datensicherung, Protokolle und Einstellungen"),
    ("Über VermView", "Informationen zur Anwendung"),
)


class MainWindow(QMainWindow):
    def __init__(self, database_path: Path, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.database_path = database_path
        self.session_factory = session_factory
        self.undo_manager = UndoManager(self)
        self.setWindowTitle("VermView")
        self.setMinimumSize(1050, 680)
        self.resize(1280, 800)
        self.undo_manager.notification.connect(
            lambda message: self.statusBar().showMessage(message, 5000)
        )
        self.undo_manager.failed.connect(
            lambda title, message: QMessageBox.warning(self, title, message)
        )
        self.undo_manager.state_changed.connect(self._refresh_current_page)
        undo_shortcut = QShortcut(QKeySequence.StandardKey.Undo, self)
        undo_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        undo_shortcut.activated.connect(self.undo_manager.undo)
        redo_shortcut = QShortcut(QKeySequence.StandardKey.Redo, self)
        redo_shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        redo_shortcut.activated.connect(self.undo_manager.redo)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget(objectName="RootWidget")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        navigation, buttons = self._create_navigation()
        self.navigation_buttons = buttons
        self.pages = QStackedWidget()
        for title, _subtitle in PAGES:
            if title == "Dashboard":
                page = DashboardPage(self.database_path, self.session_factory)
            elif title == "Kalender":
                page = CalendarV2Page(self.session_factory, self.undo_manager)
            elif title == "Vorgänge":
                page = BookingPage(self.session_factory, self.undo_manager)
            elif title == "Kunden":
                page = CustomerPage(self.session_factory, self.undo_manager)
            elif title == "Unterkünfte":
                page = ApartmentPage(self.session_factory, self.undo_manager)
            elif title == "Stammdaten":
                page = BusinessProfilePage(self.session_factory, self.undo_manager)
            elif title == "Rechnungen":
                page = InvoicePage(
                    self.session_factory,
                    self.database_path.parent.parent / "documents" / "invoices",
                )
            elif title == "Auswertungen":
                page = ReportingPage(self.session_factory)
            elif title == "Einstellungen":
                page = SettingsPage()
            elif title == "Hilfe":
                page = HelpPage()
            elif title == "Verwaltung":
                page = AdministrationPage(self.database_path, self.session_factory)
            elif title == "Über VermView":
                page = QWidget()
                about_layout = QVBoxLayout(page)
                about_layout.setContentsMargins(36, 30, 36, 36)
                about_layout.addWidget(QLabel(title, objectName="PageTitle"))
                about_layout.addWidget(QLabel(f"Version {__version__}"))
                about_layout.addWidget(
                    QLabel("Lokale Verwaltung für Unterkünfte, Buchungen und Rechnungen.")
                )
                about_layout.addStretch(1)
            else:  # pragma: no cover - PAGES and page construction must stay exhaustive.
                raise RuntimeError(f"Keine Seite für Navigationseintrag definiert: {title}")
            self.pages.addWidget(page)

        dashboard = self.pages.widget(0)
        if isinstance(dashboard, DashboardPage):
            dashboard.calendar_requested.connect(lambda: self._show_page(1))
            invoices_index = next(
                index for index, item in enumerate(PAGES) if item[0] == "Rechnungen"
            )
            dashboard.invoices_requested.connect(
                lambda: self._show_page(invoices_index)
            )
        settings_page = next(
            (self.pages.widget(index) for index in range(self.pages.count())
             if isinstance(self.pages.widget(index), SettingsPage)),
            None,
        )
        calendar_page = self.pages.widget(1)
        if isinstance(settings_page, SettingsPage) and isinstance(
            calendar_page, CalendarV2Page
        ):
            settings_page.preferences_changed.connect(calendar_page.apply_preferences)

        for index, button in enumerate(buttons):
            button.clicked.connect(lambda checked=False, page=index: self._show_page(page))

        root_layout.addWidget(navigation)
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        buttons[0].setChecked(True)

    def _show_page(self, index: int) -> None:
        self.navigation_buttons[index].setChecked(True)
        self.pages.setCurrentIndex(index)
        page = self.pages.currentWidget()
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _refresh_current_page(self) -> None:
        if not hasattr(self, "pages"):
            return
        page = self.pages.currentWidget()
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _create_navigation(self) -> tuple[QFrame, list[QPushButton]]:
        sidebar = QFrame(objectName="Sidebar")
        layout = QHBoxLayout(sidebar)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(2)

        group = QButtonGroup(sidebar)
        group.setExclusive(True)
        buttons: list[QPushButton] = []
        for title, _subtitle in PAGES:
            if title == "Über VermView":
                layout.addStretch(1)
            button = QPushButton(title)
            button.setProperty("nav", True)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(42)
            group.addButton(button)
            layout.addWidget(button)
            buttons.append(button)

        return sidebar, buttons
