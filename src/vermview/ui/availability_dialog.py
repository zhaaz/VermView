from __future__ import annotations

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment
from vermview.services.booking_service import BookingService
from vermview.services.occupancy_service import OccupancyService
from vermview.services.property_apartment_service import is_unassigned_property
from vermview.ui.date_input import DateInput
from vermview.ui.quick_reservation_dialog import QuickReservationDialog


class AvailabilityDialog(QDialog):
    reservation_created = Signal(object)

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.session_factory = session_factory
        self.occupancy_service = OccupancyService(session_factory)
        self.booking_service = BookingService(session_factory)
        self._available: list[Apartment] = []
        self.setWindowTitle("Verfügbarkeit prüfen")
        self.setMinimumSize(780, 520)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Verfügbarkeit prüfen", objectName="DialogTitle"))
        layout.addWidget(
            QLabel(
                "Zeitraum und Gästezahl eingeben, Unterkunft auswählen und anschließend "
                "vorhandenen oder neuen Kunden erfassen.",
                objectName="MutedText",
            )
        )

        search = QHBoxLayout()
        self.arrival = DateInput(QDate.currentDate())
        self.departure = DateInput(QDate.currentDate().addDays(1))
        self.guests = QSpinBox()
        self.guests.setRange(1, 100)
        self.check_button = QPushButton("Prüfen")
        self.check_button.setProperty("primary", True)
        for label, widget in (
            ("Anreise", self.arrival),
            ("Abreise", self.departure),
            ("Gäste", self.guests),
        ):
            search.addWidget(QLabel(label))
            search.addWidget(widget)
        search.addWidget(self.check_button)
        search.addStretch(1)
        layout.addLayout(search)

        self.result_table = QTableWidget(0, 4)
        self.result_table.setHorizontalHeaderLabels(
            ["Freie Unterkunft", "Objekt", "Max. Gäste", "Größe"]
        )
        self.result_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.result_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.result_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.result_table.verticalHeader().setVisible(False)
        header = self.result_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for column in (2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.result_table, 1)

        actions = QHBoxLayout()
        self.result_label = QLabel("Noch keine Prüfung durchgeführt.", objectName="MutedText")
        self.reserve_button = QPushButton("Auswählen & Kundendaten eingeben")
        self.reserve_button.setProperty("primary", True)
        self.reserve_button.setEnabled(False)
        self.close_button = QPushButton("Schließen")
        actions.addWidget(self.result_label, 1)
        actions.addWidget(self.reserve_button)
        actions.addWidget(self.close_button)
        layout.addLayout(actions)

        self.check_button.clicked.connect(self.check_availability)
        self.result_table.itemSelectionChanged.connect(self._update_actions)
        self.result_table.itemDoubleClicked.connect(lambda _item: self._start_reservation())
        self.reserve_button.clicked.connect(self._start_reservation)
        self.close_button.clicked.connect(self.accept)

    def check_availability(self) -> None:
        if not self.arrival.date().isValid():
            QMessageBox.warning(
                self, "Zeitraum prüfen", "Bitte die Anreise als TT.MM.JJJJ eingeben."
            )
            self.arrival.setFocus()
            return
        if not self.departure.date().isValid():
            QMessageBox.warning(
                self, "Zeitraum prüfen", "Bitte die Abreise als TT.MM.JJJJ eingeben."
            )
            self.departure.setFocus()
            return
        try:
            self._available = self.occupancy_service.find_available_apartments(
                start_date=self.arrival.date().toPython(),
                end_date=self.departure.date().toPython(),
                guest_count=self.guests.value(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Zeitraum prüfen", str(error))
            return
        self.result_table.setRowCount(len(self._available))
        for row, apartment in enumerate(self._available):
            values = (
                f"{apartment.code} – {apartment.name}",
                "" if is_unassigned_property(apartment.property) else apartment.property.name,
                str(apartment.max_guests),
                f"{apartment.size_sqm:g} m²" if apartment.size_sqm else "",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, apartment.id)
                self.result_table.setItem(row, column, item)
        count = len(self._available)
        self.result_label.setText(
            (
                f"{count} passende freie Unterkünfte gefunden."
                if count != 1
                else "1 passende freie Unterkunft gefunden."
            )
            if count
            else "Für diesen Zeitraum und die Gästezahl ist keine Unterkunft frei."
        )
        if count:
            self.result_table.selectRow(0)
        self._update_actions()

    def _update_actions(self) -> None:
        row = self.result_table.currentRow()
        self.reserve_button.setEnabled(0 <= row < len(self._available))

    def _start_reservation(self) -> None:
        row = self.result_table.currentRow()
        if row < 0 or row >= len(self._available):
            return
        dialog = QuickReservationDialog(
            self.session_factory,
            self._available[row],
            self.arrival.date().toPython(),
            self.departure.date().toPython(),
            self.guests.value(),
            self,
        )
        if dialog.exec() == QuickReservationDialog.DialogCode.Accepted:
            try:
                booking = self.booking_service.create_booking(dialog.booking_data())
                self.reservation_created.emit(booking)
                self.check_availability()
                QMessageBox.information(
                    self,
                    "Reservierung gespeichert",
                    f"Die Reservierung {booking.booking_number} wurde angelegt.",
                )
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))
