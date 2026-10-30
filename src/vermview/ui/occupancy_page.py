from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, ApartmentBlock, Booking
from vermview.services.block_service import BlockService
from vermview.services.booking_service import BookingService
from vermview.services.customer_service import CustomerService
from vermview.services.occupancy_service import OccupancyService
from vermview.services.property_apartment_service import ApartmentService, is_unassigned_property
from vermview.ui.block_dialog import REASON_OPTIONS, BlockDialog
from vermview.ui.booking_dialog import BookingDialog
from vermview.ui.quick_reservation_dialog import QuickReservationDialog

REASON_LABELS = dict((value, label) for label, value in REASON_OPTIONS)
STATUS_LABELS = {
    "offer": "Angebot",
    "reserved": "Reservierung",
    "booked": "Buchung",
    "completed": "Abgeschlossen",
    "cancelled": "Storniert",
}


class OccupancyPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.occupancy_service = OccupancyService(session_factory)
        self.booking_service = BookingService(session_factory)
        self.block_service = BlockService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self.customer_service = CustomerService(session_factory)
        self._available_apartments: list[Apartment] = []
        self._blocks: list[ApartmentBlock] = []
        self._calendar_start = date.today()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Belegung", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Verfügbarkeit prüfen, Reservierungen starten und Belegung überblicken",
                objectName="PageSubtitle",
            )
        )
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_calendar_tab(), "Kalender & Verfügbarkeit")
        self.tabs.addTab(self._build_blocks_tab(), "Sperrzeiten")
        layout.addWidget(self.tabs, 1)

    def _build_calendar_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        availability = QGroupBox("Freie Unterkunft finden")
        search_layout = QHBoxLayout(availability)
        self.arrival = QDateEdit(QDate.currentDate())
        self.arrival.setCalendarPopup(True)
        self.arrival.setDisplayFormat("dd.MM.yyyy")
        self.departure = QDateEdit(QDate.currentDate().addDays(1))
        self.departure.setCalendarPopup(True)
        self.departure.setDisplayFormat("dd.MM.yyyy")
        self.guests = QSpinBox()
        self.guests.setRange(1, 100)
        self.check_button = QPushButton("Verfügbarkeit prüfen")
        self.check_button.setProperty("primary", True)
        for label, widget in (
            ("Anreise", self.arrival),
            ("Abreise", self.departure),
            ("Gäste", self.guests),
        ):
            search_layout.addWidget(QLabel(label))
            search_layout.addWidget(widget)
        search_layout.addWidget(self.check_button)
        search_layout.addStretch(1)
        layout.addWidget(availability)

        self.result_table = QTableWidget(0, 4)
        self.result_table.setHorizontalHeaderLabels(
            ["Freie Unterkunft", "Objekt", "Max. Gäste", "Größe"]
        )
        self.result_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.result_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.result_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setMaximumHeight(180)
        result_header = self.result_table.horizontalHeader()
        result_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        result_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for column in (2, 3):
            result_header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self.result_table.hide()
        result_actions = QHBoxLayout()
        self.result_label = QLabel(objectName="MutedText")
        self.reserve_button = QPushButton("Reservierung starten")
        self.reserve_button.setProperty("primary", True)
        self.reserve_button.setEnabled(False)
        self.reserve_button.hide()
        result_actions.addWidget(self.result_label, 1)
        result_actions.addWidget(self.reserve_button)
        layout.addWidget(self.result_table)
        layout.addLayout(result_actions)

        calendar_actions = QHBoxLayout()
        self.previous_button = QPushButton("‹ Zurück")
        self.today_button = QPushButton("Heute")
        self.next_button = QPushButton("Weiter ›")
        self.period = QComboBox()
        for label, days in (("2 Wochen", 14), ("4 Wochen", 28), ("6 Wochen", 42)):
            self.period.addItem(label, days)
        self.period.setCurrentIndex(1)
        self.period_label = QLabel()
        for widget in (self.previous_button, self.today_button, self.next_button, self.period):
            calendar_actions.addWidget(widget)
        calendar_actions.addStretch(1)
        calendar_actions.addWidget(self.period_label)
        layout.addLayout(calendar_actions)
        layout.addWidget(
            QLabel(
                "Gelb: Angebot · Unterkunftsfarbe: Reservierung · Dunkel: Buchung · "
                "Grau: Sperre · Doppelklick öffnet den Vorgang",
                objectName="MutedText",
            )
        )

        self.calendar = QTableWidget()
        self.calendar.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.calendar.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.calendar.verticalHeader().setVisible(False)
        self.calendar.setAlternatingRowColors(False)
        self.calendar.setWordWrap(False)
        layout.addWidget(self.calendar, 1)

        self.check_button.clicked.connect(self._check_availability)
        self.result_table.itemSelectionChanged.connect(self._update_reserve_action)
        self.result_table.itemDoubleClicked.connect(lambda _item: self._start_reservation())
        self.reserve_button.clicked.connect(self._start_reservation)
        self.previous_button.clicked.connect(lambda: self._move_calendar(-1))
        self.today_button.clicked.connect(self._show_today)
        self.next_button.clicked.connect(lambda: self._move_calendar(1))
        self.period.currentIndexChanged.connect(self._refresh_calendar)
        self.calendar.itemDoubleClicked.connect(self._open_calendar_item)
        return tab

    def _build_blocks_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        self.block_search = QLineEdit()
        self.block_search.setPlaceholderText("Sperrzeit oder Unterkunft suchen …")
        self.block_search.setClearButtonEnabled(True)
        self.new_block_button = QPushButton("+ Neue Sperrzeit")
        self.new_block_button.setProperty("primary", True)
        self.edit_block_button = QPushButton("Bearbeiten")
        self.delete_block_button = QPushButton("Löschen")
        toolbar.addWidget(self.block_search, 1)
        toolbar.addWidget(self.edit_block_button)
        toolbar.addWidget(self.delete_block_button)
        toolbar.addWidget(self.new_block_button)
        layout.addLayout(toolbar)

        self.block_table = QTableWidget(0, 5)
        self.block_table.setHorizontalHeaderLabels(
            ["Unterkunft", "Beginn", "Ende", "Grund", "Notiz"]
        )
        self.block_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.block_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.block_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.block_table.setAlternatingRowColors(True)
        self.block_table.verticalHeader().setVisible(False)
        header = self.block_table.horizontalHeader()
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (0, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.block_table, 1)
        self.block_empty_label = QLabel("Noch keine Sperrzeiten vorhanden.")
        self.block_empty_label.setObjectName("MutedText")
        self.block_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.block_empty_label)
        self.block_search.textChanged.connect(self._apply_block_filter)
        self.new_block_button.clicked.connect(self._create_block)
        self.edit_block_button.clicked.connect(self._edit_block)
        self.delete_block_button.clicked.connect(self._delete_block)
        self.block_table.itemDoubleClicked.connect(lambda _item: self._edit_block())
        self.block_table.itemSelectionChanged.connect(self._update_block_actions)
        return tab

    def refresh(self) -> None:
        self._refresh_calendar()
        self._refresh_blocks()

    def _check_availability(self) -> None:
        try:
            self._available_apartments = self.occupancy_service.find_available_apartments(
                start_date=self.arrival.date().toPython(),
                end_date=self.departure.date().toPython(),
                guest_count=self.guests.value(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Zeitraum prüfen", str(error))
            return
        self.result_table.setRowCount(len(self._available_apartments))
        for row, apartment in enumerate(self._available_apartments):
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
        self.result_table.show()
        self.reserve_button.show()
        count = len(self._available_apartments)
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
        self._update_reserve_action()

    def _update_reserve_action(self) -> None:
        self.reserve_button.setEnabled(self.result_table.currentRow() >= 0)

    def _start_reservation(self) -> None:
        row = self.result_table.currentRow()
        if row < 0 or row >= len(self._available_apartments):
            return
        dialog = QuickReservationDialog(
            self.session_factory,
            self._available_apartments[row],
            self.arrival.date().toPython(),
            self.departure.date().toPython(),
            self.guests.value(),
            self,
        )
        if dialog.exec() == QuickReservationDialog.DialogCode.Accepted:
            try:
                booking = self.booking_service.create_booking(dialog.booking_data())
                self._calendar_start = booking.arrival_date - timedelta(days=3)
                self._refresh_calendar()
                self._check_availability()
                QMessageBox.information(
                    self,
                    "Reservierung gespeichert",
                    f"Die Reservierung {booking.booking_number} wurde angelegt.",
                )
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _calendar_days(self) -> int:
        return int(self.period.currentData() or 28)

    def _move_calendar(self, direction: int) -> None:
        self._calendar_start += timedelta(days=direction * 7)
        self._refresh_calendar()

    def _show_today(self) -> None:
        self._calendar_start = date.today()
        self._refresh_calendar()

    def _refresh_calendar(self) -> None:
        days = self._calendar_days()
        end = self._calendar_start + timedelta(days=days - 1)
        data = self.occupancy_service.calendar_data(start_date=self._calendar_start, end_date=end)
        self.period_label.setText(f"{self._calendar_start:%d.%m.%Y} – {end:%d.%m.%Y}")
        self.calendar.clear()
        self.calendar.setRowCount(len(data.apartments))
        self.calendar.setColumnCount(days + 1)
        self.calendar.setHorizontalHeaderLabels(
            ["Unterkunft"]
            + [
                (self._calendar_start + timedelta(days=offset)).strftime("%a\n%d.%m.")
                for offset in range(days)
            ]
        )
        self.calendar.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        for column in range(1, days + 1):
            self.calendar.setColumnWidth(column, 54)
        rows = {item.id: row for row, item in enumerate(data.apartments)}
        for row, apartment in enumerate(data.apartments):
            label = QTableWidgetItem(
                f"{apartment.code} – {apartment.name}  ·  max. {apartment.max_guests}"
            )
            label.setData(Qt.ItemDataRole.UserRole, ("apartment", apartment.id))
            self.calendar.setItem(row, 0, label)
            self.calendar.setRowHeight(row, 38)
        for booking in data.bookings:
            if booking.status != "cancelled" and booking.apartment_id in rows:
                self._paint_booking(rows[booking.apartment_id], booking, days)
        for block in data.blocks:
            if block.apartment_id in rows:
                self._paint_block(rows[block.apartment_id], block, days)

    def _paint_booking(self, row: int, booking: Booking, days: int) -> None:
        start = max(booking.arrival_date, self._calendar_start)
        end = min(booking.departure_date, self._calendar_start + timedelta(days=days - 1))
        color = QColor(booking.apartment.color)
        if booking.status == "offer":
            color = QColor("#FDE68A")
        elif booking.status == "booked":
            color = color.darker(115)
        tooltip = (
            f"{booking.booking_number} · {STATUS_LABELS.get(booking.status, booking.status)}\n"
            f"{booking.customer.display_name}\n"
            f"{booking.arrival_date:%d.%m.%Y} – {booking.departure_date:%d.%m.%Y}"
        )
        current = start
        while current <= end:
            column = (current - self._calendar_start).days + 1
            item = QTableWidgetItem(booking.booking_number if current == start else "")
            item.setData(Qt.ItemDataRole.UserRole, ("booking", booking.id))
            item.setToolTip(tooltip)
            item.setBackground(color)
            item.setForeground(QColor("#FFFFFF") if color.lightness() < 145 else QColor("#172033"))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.calendar.setItem(row, column, item)
            current += timedelta(days=1)

    def _paint_block(self, row: int, block: ApartmentBlock, days: int) -> None:
        start = max(block.start_date, self._calendar_start)
        end = min(block.end_date, self._calendar_start + timedelta(days=days - 1))
        current = start
        while current <= end:
            column = (current - self._calendar_start).days + 1
            item = QTableWidgetItem("Sperre" if current == start else "")
            item.setData(Qt.ItemDataRole.UserRole, ("block", block.id))
            item.setToolTip(
                f"Sperrzeit · {REASON_LABELS.get(block.reason, block.reason)}\n"
                f"{block.start_date:%d.%m.%Y} – {block.end_date:%d.%m.%Y}"
            )
            item.setBackground(QColor("#CBD5E1"))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.calendar.setItem(row, column, item)
            current += timedelta(days=1)

    def _open_calendar_item(self, item: QTableWidgetItem) -> None:
        item_data = item.data(Qt.ItemDataRole.UserRole)
        if not item_data or item_data[0] != "booking":
            return
        booking = self.booking_service.get_booking(item_data[1])
        if booking is None:
            self._refresh_calendar()
            return
        apartments = self.apartment_service.list_apartments()
        customers = self.customer_service.list_customers()
        if all(entry.id != booking.apartment.id for entry in apartments):
            apartments.append(booking.apartment)
        if all(entry.id != booking.customer.id for entry in customers):
            customers.append(booking.customer)
        dialog = BookingDialog(apartments, customers, booking, self)
        if dialog.exec() == BookingDialog.DialogCode.Accepted:
            try:
                self.booking_service.update_booking(booking.id, dialog.booking_data())
                self._refresh_calendar()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _refresh_blocks(self) -> None:
        self._blocks = self.block_service.list_blocks()
        self.block_table.setRowCount(len(self._blocks))
        for row, block in enumerate(self._blocks):
            values = (
                f"{block.apartment.code} – {block.apartment.name}",
                block.start_date.strftime("%d.%m.%Y"),
                block.end_date.strftime("%d.%m.%Y"),
                REASON_LABELS.get(block.reason, block.reason),
                block.notes or "",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, block.id)
                self.block_table.setItem(row, column, item)
        self._apply_block_filter()
        self._update_block_actions()

    def _apply_block_filter(self) -> None:
        needle = self.block_search.text().strip().casefold()
        visible_rows = 0
        for row, block in enumerate(self._blocks):
            haystack = " ".join(
                (
                    block.apartment.code,
                    block.apartment.name,
                    REASON_LABELS.get(block.reason, block.reason),
                    block.notes or "",
                )
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.block_table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.block_empty_label.setVisible(visible_rows == 0)

    def _selected_block_id(self) -> int | None:
        row = self.block_table.currentRow()
        item = self.block_table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_block_actions(self) -> None:
        selected = self._selected_block_id() is not None
        self.edit_block_button.setEnabled(selected)
        self.delete_block_button.setEnabled(selected)

    def _create_block(self) -> None:
        apartments = self.apartment_service.list_apartments()
        if not apartments:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine aktive Unterkunft anlegen.",
            )
            return
        dialog = BlockDialog(apartments, parent=self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.block_service.create_block(dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_block(self) -> None:
        block_id = self._selected_block_id()
        if block_id is None:
            return
        block = self.block_service.get_block(block_id)
        if block is None:
            QMessageBox.warning(self, "Nicht gefunden", "Die Sperrzeit existiert nicht mehr.")
            self.refresh()
            return
        apartments = self.apartment_service.list_apartments()
        if all(item.id != block.apartment.id for item in apartments):
            apartments.append(block.apartment)
        dialog = BlockDialog(apartments, block, self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.block_service.update_block(block_id, dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _delete_block(self) -> None:
        block_id = self._selected_block_id()
        if block_id is None:
            return
        if (
            QMessageBox.question(
                self, "Sperrzeit löschen", "Soll die ausgewählte Sperrzeit gelöscht werden?"
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.block_service.delete_block(block_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
