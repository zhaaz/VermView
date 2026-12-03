from __future__ import annotations

from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.services.dashboard_service import DashboardBooking, DashboardService


class DashboardPage(QWidget):
    calendar_requested = Signal()
    invoices_requested = Signal()

    def __init__(
        self,
        database_path: Path,
        session_factory: sessionmaker[Session],
    ) -> None:
        super().__init__()
        self.service = DashboardService(session_factory, database_path.parent.parent / "backups")
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 30)
        layout.setSpacing(14)
        title_row = QHBoxLayout()
        title_row.addWidget(QLabel("Dashboard", objectName="PageTitle"))
        title_row.addStretch(1)
        refresh_button = QPushButton("Aktualisieren")
        title_row.addWidget(refresh_button)
        layout.addLayout(title_row)
        self.subtitle = QLabel(objectName="PageSubtitle")
        layout.addWidget(self.subtitle)

        cards = QGridLayout()
        self.arrivals_value = self._metric_card(cards, 0, 0, "Anreisen heute")
        self.departures_value = self._metric_card(cards, 0, 1, "Abreisen heute")
        self.occupancy_value = self._metric_card(cards, 0, 2, "Belegt / aktiv")
        self.free_value = self._metric_card(cards, 0, 3, "Heute frei")
        self.reservations_value = self._metric_card(cards, 1, 0, "Fristen überfällig")
        self.invoices_value = self._metric_card(cards, 1, 1, "Offene Rechnungen")
        self.invoice_total_value = self._metric_card(cards, 1, 2, "Offener Betrag")
        self.backup_value = self._metric_card(cards, 1, 3, "Letzte Sicherung")
        layout.addLayout(cards)

        tables = QHBoxLayout()
        self.arrivals_table = self._booking_table("Anreisen")
        self.departures_table = self._booking_table("Abreisen")
        tables.addWidget(self.arrivals_table, 1)
        tables.addWidget(self.departures_table, 1)
        layout.addLayout(tables, 1)

        actions = QHBoxLayout()
        calendar_button = QPushButton("Kalender öffnen")
        invoices_button = QPushButton("Rechnungen öffnen")
        actions.addStretch(1)
        actions.addWidget(calendar_button)
        actions.addWidget(invoices_button)
        layout.addLayout(actions)
        refresh_button.clicked.connect(self.refresh)
        calendar_button.clicked.connect(self.calendar_requested)
        invoices_button.clicked.connect(self.invoices_requested)

    @staticmethod
    def _metric_card(layout: QGridLayout, row: int, column: int, title: str) -> QLabel:
        card = QFrame(objectName="Card")
        card_layout = QVBoxLayout(card)
        card_layout.addWidget(QLabel(title, objectName="MutedText"))
        value = QLabel("–", objectName="CardTitle")
        card_layout.addWidget(value)
        layout.addWidget(card, row, column)
        return value

    @staticmethod
    def _booking_table(title: str) -> QTableWidget:
        table = QTableWidget(0, 3)
        table.setObjectName(title)
        table.setHorizontalHeaderLabels((title, "Unterkunft", "Gast"))
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        return table

    def refresh(self) -> None:
        summary = self.service.summary()
        self.subtitle.setText(f"Tagesüberblick für {date.today():%d.%m.%Y}")
        self.arrivals_value.setText(str(len(summary.arrivals)))
        self.departures_value.setText(str(len(summary.departures)))
        self.occupancy_value.setText(
            f"{summary.occupied_apartments} / {summary.active_apartments}"
        )
        self.free_value.setText(str(summary.free_apartments))
        self.reservations_value.setText(str(summary.expired_reservations))
        self.invoices_value.setText(str(summary.unpaid_invoices))
        self.invoice_total_value.setText(
            f"{summary.unpaid_total:.2f} €".replace(".", ",")
        )
        self.backup_value.setText(
            summary.latest_backup.astimezone().strftime("%d.%m. %H:%M")
            if summary.latest_backup
            else "Noch keine"
        )
        self._fill_table(self.arrivals_table, summary.arrivals)
        self._fill_table(self.departures_table, summary.departures)

    @staticmethod
    def _fill_table(table: QTableWidget, rows: tuple[DashboardBooking, ...]) -> None:
        table.setRowCount(max(1, len(rows)))
        if not rows:
            empty = QTableWidgetItem("Keine Einträge")
            empty.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(0, 0, empty)
            table.setSpan(0, 0, 1, 3)
            return
        table.clearSpans()
        for row, item in enumerate(rows):
            for column, value in enumerate((item.booking_number, item.apartment, item.guest)):
                table.setItem(row, column, QTableWidgetItem(value))
