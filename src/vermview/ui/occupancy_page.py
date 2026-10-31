from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import ApartmentBlock, Booking
from vermview.services.block_service import BlockService
from vermview.services.booking_service import BookingService
from vermview.services.customer_service import CustomerService
from vermview.services.occupancy_service import OccupancyService
from vermview.services.property_apartment_service import ApartmentService
from vermview.ui.availability_dialog import AvailabilityDialog
from vermview.ui.block_dialog import REASON_OPTIONS, BlockDialog
from vermview.ui.booking_dialog import DELETED_RESULT, BookingDialog
from vermview.ui.date_input import DateInput

REASON_LABELS = dict((value, label) for label, value in REASON_OPTIONS)
STATUS_LABELS = {
    "offer": "Angebot",
    "reserved": "Reservierung",
    "booked": "Buchung",
    "completed": "Abgeschlossen",
    "cancelled": "Storniert",
}
GERMAN_WEEKDAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
CALENDAR_PERIODS = (
    ("2 Wochen", 14),
    ("4 Wochen", 28),
    ("6 Wochen", 42),
    ("1 Jahr", 365),
    ("2 Jahre", 730),
    ("3 Jahre", 1095),
)


class OccupancyPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.occupancy_service = OccupancyService(session_factory)
        self.booking_service = BookingService(session_factory)
        self.block_service = BlockService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self.customer_service = CustomerService(session_factory)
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

        calendar_actions = QHBoxLayout()
        self.availability_button = QPushButton("Verfügbarkeit prüfen")
        self.availability_button.setProperty("primary", True)
        self.previous_button = QPushButton("‹ Zurück")
        self.today_button = QPushButton("Heute")
        self.next_button = QPushButton("Weiter ›")
        self.period = QComboBox()
        for label, days in CALENDAR_PERIODS:
            self.period.addItem(label, days)
        self.period.setCurrentIndex(1)
        self.period_label = QLabel()
        calendar_actions.addWidget(self.availability_button)
        calendar_actions.addSpacing(12)
        for widget in (self.previous_button, self.today_button, self.next_button):
            calendar_actions.addWidget(widget)
        calendar_actions.addWidget(QLabel("Ansicht:"))
        calendar_actions.addWidget(self.period)
        calendar_actions.addStretch(1)
        calendar_actions.addWidget(self.period_label)
        layout.addLayout(calendar_actions)

        jump_actions = QHBoxLayout()
        jump_actions.addWidget(QLabel("Zu Tag oder Monat springen:"))
        self.jump_date = DateInput(QDate.currentDate())
        self.jump_date.setMaximumWidth(150)
        self.jump_button = QPushButton("Springen")
        jump_actions.addWidget(self.jump_date)
        jump_actions.addWidget(self.jump_button)
        jump_actions.addStretch(1)
        layout.addLayout(jump_actions)
        layout.addWidget(
            QLabel(
                "Gelb: Angebot · Unterkunftsfarbe: Reservierung · Dunkel: Buchung · "
                "Grau: Sperre · Doppelklick öffnet oder erstellt einen Vorgang",
                objectName="MutedText",
            )
        )

        self.accommodation_table = QTableWidget()
        self.accommodation_table.setColumnCount(1)
        self.accommodation_table.setHorizontalHeaderLabels(["Unterkunft"])
        self.accommodation_table.setFixedWidth(285)
        self.accommodation_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.accommodation_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.accommodation_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.accommodation_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.accommodation_table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.accommodation_table.verticalHeader().setVisible(False)
        self.accommodation_table.horizontalHeader().setStretchLastSection(True)
        self.accommodation_table.horizontalHeader().setFixedHeight(48)

        self.calendar = QTableWidget()
        self.calendar.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.calendar.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.calendar.verticalHeader().setVisible(False)
        self.calendar.horizontalHeader().setFixedHeight(48)
        self.calendar.setAlternatingRowColors(False)
        self.calendar.setWordWrap(False)
        self.calendar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.calendar.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.calendar.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        calendar_tables = QHBoxLayout()
        calendar_tables.setSpacing(0)
        accommodation_column = QVBoxLayout()
        accommodation_column.setContentsMargins(0, 0, 0, 0)
        accommodation_column.setSpacing(0)
        accommodation_column.addWidget(self.accommodation_table, 1)
        scrollbar_spacer = QWidget()
        scrollbar_spacer.setFixedHeight(self.calendar.horizontalScrollBar().sizeHint().height())
        accommodation_column.addWidget(scrollbar_spacer)
        calendar_tables.addLayout(accommodation_column)
        calendar_tables.addWidget(self.calendar, 1)
        layout.addLayout(calendar_tables, 1)

        self.availability_button.clicked.connect(self._open_availability)
        self.previous_button.clicked.connect(lambda: self._move_calendar(-1))
        self.today_button.clicked.connect(self._show_today)
        self.next_button.clicked.connect(lambda: self._move_calendar(1))
        self.period.currentIndexChanged.connect(self._refresh_calendar)
        self.jump_button.clicked.connect(self._jump_to_date)
        self.calendar.itemDoubleClicked.connect(self._open_calendar_item)
        self.calendar.verticalScrollBar().valueChanged.connect(
            self.accommodation_table.verticalScrollBar().setValue
        )
        self.accommodation_table.verticalScrollBar().valueChanged.connect(
            self.calendar.verticalScrollBar().setValue
        )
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

    def _open_availability(self) -> None:
        dialog = AvailabilityDialog(self.session_factory, self)
        dialog.reservation_created.connect(self._show_created_reservation)
        dialog.exec()

    def _show_created_reservation(self, booking: Booking) -> None:
        self._calendar_start = booking.arrival_date - timedelta(days=3)
        self._refresh_calendar()

    def _calendar_days(self) -> int:
        return int(self.period.currentData() or 28)

    def _move_calendar(self, direction: int) -> None:
        self._calendar_start += timedelta(days=direction * 7)
        self.jump_date.setDate(
            QDate(
                self._calendar_start.year,
                self._calendar_start.month,
                self._calendar_start.day,
            )
        )
        self._refresh_calendar()

    def _show_today(self) -> None:
        self._calendar_start = date.today()
        self.jump_date.setDate(QDate.currentDate())
        self._refresh_calendar()

    def _jump_to_date(self) -> None:
        if not self.jump_date.date().isValid():
            QMessageBox.warning(self, "Datum prüfen", "Bitte ein Datum als TT.MM.JJJJ eingeben.")
            return
        self._calendar_start = self.jump_date.date().toPython()
        self._refresh_calendar()

    def _refresh_calendar(self) -> None:
        days = self._calendar_days()
        end = self._calendar_start + timedelta(days=days - 1)
        data = self.occupancy_service.calendar_data(start_date=self._calendar_start, end_date=end)
        year_label = (
            str(self._calendar_start.year)
            if self._calendar_start.year == end.year
            else f"{self._calendar_start.year}–{end.year}"
        )
        self.period_label.setText(
            f"Jahr {year_label} · {self._calendar_start:%d.%m.%Y} – {end:%d.%m.%Y}"
        )
        self.accommodation_table.clearContents()
        self.accommodation_table.setRowCount(len(data.apartments))
        self.calendar.clear()
        self.calendar.setRowCount(len(data.apartments))
        self.calendar.setColumnCount(days)
        self.calendar.setHorizontalHeaderLabels(
            [
                f"{GERMAN_WEEKDAYS[(self._calendar_start + timedelta(days=offset)).weekday()]}\n"
                f"{(self._calendar_start + timedelta(days=offset)):%d.%m.}"
                for offset in range(days)
            ]
        )
        for column in range(days):
            self.calendar.setColumnWidth(column, 54)
        rows = {item.id: row for row, item in enumerate(data.apartments)}
        for row, apartment in enumerate(data.apartments):
            label = QTableWidgetItem(
                f"{apartment.code} – {apartment.name}  ·  max. {apartment.max_guests}"
            )
            label.setData(Qt.ItemDataRole.UserRole, ("apartment", apartment.id))
            color = QColor(apartment.color)
            label.setBackground(color)
            label.setForeground(QColor("#FFFFFF") if color.lightness() < 145 else QColor("#172033"))
            self.accommodation_table.setItem(row, 0, label)
            self.accommodation_table.setRowHeight(row, 28)
            self.calendar.setRowHeight(row, 28)
            row_color = self._calendar_row_color(color)
            for column in range(days):
                cell_date = self._calendar_start + timedelta(days=column)
                item = QTableWidgetItem()
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    ("empty", apartment.id, cell_date),
                )
                item.setBackground(row_color)
                self.calendar.setItem(row, column, item)
        for booking in data.bookings:
            if booking.status != "cancelled" and booking.apartment_id in rows:
                self._paint_booking(rows[booking.apartment_id], booking, days)
        for block in data.blocks:
            if block.apartment_id in rows:
                self._paint_block(rows[block.apartment_id], block, days)

    @staticmethod
    def _calendar_row_color(color: QColor) -> QColor:
        opacity = 0.2
        return QColor(
            round(255 + (color.red() - 255) * opacity),
            round(255 + (color.green() - 255) * opacity),
            round(255 + (color.blue() - 255) * opacity),
        )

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
            column = (current - self._calendar_start).days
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
            column = (current - self._calendar_start).days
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
        if not item_data:
            return
        if item_data[0] == "empty":
            self._create_booking_from_calendar(item_data[1], item_data[2])
            return
        if item_data[0] != "booking":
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
        dialog = BookingDialog(self.session_factory, apartments, customers, booking, self)
        result = dialog.exec()
        if result == DELETED_RESULT:
            self._refresh_calendar()
        elif result == BookingDialog.DialogCode.Accepted:
            try:
                self.booking_service.update_booking(booking.id, dialog.booking_data())
                self._refresh_calendar()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _create_booking_from_calendar(self, apartment_id: int, arrival_date: date) -> None:
        apartments = self.apartment_service.list_apartments()
        customers = self.customer_service.list_customers()
        if not apartments or not customers:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine aktive Unterkunft und einen aktiven Kunden anlegen.",
            )
            return
        dialog = BookingDialog(
            self.session_factory,
            apartments,
            customers,
            parent=self,
            initial_apartment_id=apartment_id,
            initial_arrival_date=arrival_date,
            initial_departure_date=arrival_date + timedelta(days=1),
        )
        if dialog.exec() == BookingDialog.DialogCode.Accepted:
            try:
                self.booking_service.create_booking(dialog.booking_data())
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
