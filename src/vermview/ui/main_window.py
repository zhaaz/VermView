from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.ui.apartment_page import ApartmentPage
from vermview.ui.booking_page import BookingPage
from vermview.ui.customer_page import CustomerPage
from vermview.ui.occupancy_page import OccupancyPage
from vermview.ui.owner_page import OwnerPage
from vermview.ui.property_page import PropertyPage

PAGES: tuple[tuple[str, str], ...] = (
    ("Übersicht", "Aktueller Stand und wichtige Hinweise"),
    ("Belegung", "Kalender und Apartmentbelegung"),
    ("Vorgänge", "Angebote, Reservierungen und Buchungen"),
    ("Kunden", "Kontakt- und Rechnungsdaten"),
    ("Objekte", "Standorte, Anschriften und Gastinformationen"),
    ("Apartments", "Apartments und Stammdaten"),
    ("Eigentümer", "Eigentümer und Apartmentzuordnung"),
    ("Rechnungen", "Rechnungsübersicht und PDF-Ausgabe"),
    ("Auswertungen", "Auslastung und Kennzahlen"),
    ("Verwaltung", "Datensicherung, Protokolle und Einstellungen"),
)


class MainWindow(QMainWindow):
    def __init__(
        self, database_path: Path, session_factory: sessionmaker[Session]
    ) -> None:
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
            elif title == "Objekte":
                page = PropertyPage(self.session_factory)
            elif title == "Apartments":
                page = ApartmentPage(self.session_factory)
            elif title == "Eigentümer":
                page = OwnerPage(self.session_factory)
            else:
                page = self._create_page(title, subtitle, is_overview=index == 0)
            self.pages.addWidget(page)

        for index, button in enumerate(buttons):
            button.clicked.connect(
                lambda checked=False, page=index: self.pages.setCurrentIndex(page)
            )

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        buttons[0].setChecked(True)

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

