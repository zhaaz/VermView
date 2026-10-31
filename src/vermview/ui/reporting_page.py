from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.services.reporting_service import ReportingService


class ReportingPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.service = ReportingService(session_factory)
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Auswertungen", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Belegung, Vorgänge und vereinbarte Umsätze nach Kalenderjahr",
                objectName="PageSubtitle",
            )
        )
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Jahr:"))
        self.year = QSpinBox()
        self.year.setRange(2000, 2200)
        self.year.setValue(date.today().year)
        self.refresh_button = QPushButton("Auswertung aktualisieren")
        controls.addWidget(self.year)
        controls.addWidget(self.refresh_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        cards = QHBoxLayout()
        self.apartments_value = self._metric_card(cards, "Aktive Unterkünfte")
        self.occupancy_value = self._metric_card(cards, "Belegte Tage")
        self.bookings_value = self._metric_card(cards, "Buchungen")
        self.revenue_value = self._metric_card(cards, "Vereinbarter Umsatz")
        layout.addLayout(cards)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ("Unterkunft", "Max. Gäste", "Belegte Tage", "Reservierungen", "Buchungen", "Umsatz")
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in range(1, 6):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)
        self.refresh_button.clicked.connect(self.refresh)

    @staticmethod
    def _metric_card(layout: QHBoxLayout, title: str) -> QLabel:
        card = QFrame(objectName="Card")
        card_layout = QVBoxLayout(card)
        card_layout.addWidget(QLabel(title, objectName="MutedText"))
        value = QLabel("–", objectName="CardTitle")
        card_layout.addWidget(value)
        layout.addWidget(card, 1)
        return value

    def refresh(self) -> None:
        report = self.service.annual_report(self.year.value())
        self.apartments_value.setText(str(report.active_apartments))
        self.occupancy_value.setText(str(report.occupied_days))
        self.bookings_value.setText(str(report.bookings))
        self.revenue_value.setText(f"{report.revenue:.2f} €".replace(".", ","))
        self.table.setRowCount(len(report.apartments))
        for row, item in enumerate(report.apartments):
            values = (
                f"{item.code} – {item.name}",
                str(item.max_guests),
                str(item.occupied_days),
                str(item.reservations),
                str(item.bookings),
                f"{item.revenue:.2f} €".replace(".", ","),
            )
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column > 0:
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, cell)
