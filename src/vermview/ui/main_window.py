from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.backup import create_backup, restore_backup
from vermview.ui.apartment_page import ApartmentPage
from vermview.ui.booking_page import BookingPage
from vermview.ui.business_profile_page import BusinessProfilePage
from vermview.ui.customer_page import CustomerPage
from vermview.ui.help_page import HelpPage
from vermview.ui.invoice_page import InvoicePage
from vermview.ui.occupancy_page import OccupancyPage
from vermview.ui.reporting_page import ReportingPage

PAGES: tuple[tuple[str, str], ...] = (
    ("Belegung", "Kalender und Unterkunftsbelegung"),
    ("Vorgänge", "Angebote, Reservierungen und Buchungen"),
    ("Kunden", "Kontakt- und Rechnungsdaten"),
    ("Unterkünfte", "Wohnungen, Apartments und vermietbare Einheiten"),
    ("Stammdaten", "Eigene Angaben für Angebote und Rechnungen"),
    ("Rechnungen", "Rechnungsübersicht und PDF-Ausgabe"),
    ("Auswertungen", "Auslastung und Kennzahlen"),
    ("Hilfe", "Arbeitsablauf und Bedienhinweise"),
    ("Verwaltung", "Datensicherung, Protokolle und Einstellungen"),
)


class MainWindow(QMainWindow):
    def __init__(self, database_path: Path, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.database_path = database_path
        self.session_factory = session_factory
        self.setWindowTitle("VermView")
        self.setMinimumSize(1050, 680)
        self.resize(1280, 800)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget(objectName="RootWidget")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar, buttons = self._create_sidebar()
        self.pages = QStackedWidget()
        for index, (title, subtitle) in enumerate(PAGES):
            if title == "Belegung":
                page = OccupancyPage(self.session_factory)
            elif title == "Vorgänge":
                page = BookingPage(self.session_factory)
            elif title == "Kunden":
                page = CustomerPage(self.session_factory)
            elif title == "Unterkünfte":
                page = ApartmentPage(self.session_factory)
            elif title == "Stammdaten":
                page = BusinessProfilePage(self.session_factory)
            elif title == "Rechnungen":
                page = InvoicePage(
                    self.session_factory,
                    self.database_path.parent.parent / "documents" / "invoices",
                )
            elif title == "Auswertungen":
                page = ReportingPage(self.session_factory)
            elif title == "Hilfe":
                page = HelpPage()
            elif title == "Verwaltung":
                page = self._backup_page()
            else:
                page = self._create_page(title, subtitle, is_overview=index == 0)
            self.pages.addWidget(page)

        for index, button in enumerate(buttons):
            button.clicked.connect(lambda checked=False, page=index: self._show_page(page))

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        buttons[0].setChecked(True)

    def _backup_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.addWidget(QLabel("Datensicherung", objectName="PageTitle"))
        save = QPushButton("Sicherung erstellen")
        restore = QPushButton("In neuen Datenordner wiederherstellen")
        save.clicked.connect(self._save_backup)
        restore.clicked.connect(self._restore_backup)
        layout.addWidget(save)
        layout.addWidget(restore)
        layout.addStretch()
        return page

    def _save_backup(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Sicherung speichern", "VermView-Sicherung.zip", "ZIP (*.zip)"
        )
        if filename:
            try:
                create_backup(self.database_path, Path(filename))
            except Exception as error:
                QMessageBox.warning(self, "Sicherung fehlgeschlagen", str(error))
            else:
                QMessageBox.information(self, "Datensicherung", "Die Sicherung wurde gespeichert.")

    def _restore_backup(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(self, "Sicherung wählen", "", "ZIP (*.zip)")
        if not filename:
            return
        parent = QFileDialog.getExistingDirectory(self, "Übergeordneten Ordner auswählen")
        if not parent:
            return
        destination = Path(parent) / "VermView-Wiederhergestellt"
        try:
            restore_backup(Path(filename), destination)
        except Exception as error:
            QMessageBox.warning(self, "Wiederherstellung fehlgeschlagen", str(error))
        else:
            QMessageBox.information(
                self,
                "Sicherung wiederhergestellt",
                f"Datenordner: {destination}\n\n"
                "Setze VERMVIEW_DATA_DIR beim nächsten Start auf diesen Ordner.",
            )

    def _show_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        page = self.pages.currentWidget()
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _create_sidebar(self) -> tuple[QFrame, list[QPushButton]]:
        sidebar = QFrame(objectName="Sidebar")
        sidebar.setFixedWidth(230)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 24, 16, 18)
        layout.setSpacing(5)

        brand = QLabel("VermView", objectName="Brand")
        caption = QLabel("Boardinghouse Verwaltung", objectName="BrandCaption")
        layout.addWidget(brand)
        layout.addWidget(caption)

        group = QButtonGroup(sidebar)
        group.setExclusive(True)
        buttons: list[QPushButton] = []
        for title, _subtitle in PAGES:
            button = QPushButton(title)
            button.setProperty("nav", True)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(42)
            group.addButton(button)
            layout.addWidget(button)
            buttons.append(button)

        layout.addStretch(1)
        version = QLabel(f"Version {__version__}")
        version.setStyleSheet("color: #77839B; padding: 8px 12px;")
        layout.addWidget(version)
        return sidebar, buttons

    def _create_page(self, title: str, subtitle: str, *, is_overview: bool) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(8)

        layout.addWidget(QLabel(title, objectName="PageTitle"))
        layout.addWidget(QLabel(subtitle, objectName="PageSubtitle"))
        layout.addSpacing(20)

        if is_overview:
            layout.addWidget(self._database_card())
        else:
            layout.addWidget(
                self._placeholder_card(
                    "Bereich vorbereitet",
                    "Diese Funktion wird in einem der nächsten Entwicklungsschritte ergänzt.",
                )
            )
        layout.addStretch(1)
        return page

    def _database_card(self) -> QFrame:
        card = QFrame(objectName="Card")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(QLabel("Systemstatus", objectName="CardTitle"))
        top.addStretch(1)
        top.addWidget(QLabel("Datenbank bereit", objectName="StatusBadge"))
        layout.addLayout(top)
        layout.addWidget(QLabel("VermView wurde erfolgreich gestartet.", objectName="MutedText"))
        path_label = QLabel(f"Datenbank: {self.database_path}", objectName="MutedText")
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setWordWrap(True)
        layout.addWidget(path_label)
        return card

    @staticmethod
    def _placeholder_card(title: str, lines: str | Iterable[str]) -> QFrame:
        card = QFrame(objectName="Card")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)
        layout.addWidget(QLabel(title, objectName="CardTitle"))
        text = lines if isinstance(lines, str) else "\n".join(lines)
        label = QLabel(text, objectName="MutedText")
        label.setWordWrap(True)
        layout.addWidget(label)
        return card
