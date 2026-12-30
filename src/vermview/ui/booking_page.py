from __future__ import annotations

from datetime import datetime
from typing import TypeVar

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Booking, Customer
from vermview.services.booking_service import BookingService
from vermview.services.booking_undo import CreateBookingCommand, UpdateBookingCommand
from vermview.services.customer_service import CustomerService
from vermview.services.property_apartment_service import ApartmentService
from vermview.services.undo_service import UndoManager
from vermview.ui.booking_dialog import DELETED_RESULT, BookingDialog

STATUS_LABELS = {
    "offer": "Anfrage",
    "reserved": "Reservierung (Altbestand)",
    "booked": "Buchung",
    "completed": "Ausgecheckt",
    "cancelled": "Storniert",
}

Assignment = TypeVar("Assignment", Apartment, Customer)


class BookingPage(QWidget):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        undo_manager: UndoManager | None = None,
    ) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.service = BookingService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self.customer_service = CustomerService(session_factory)
        self.undo_manager = undo_manager or UndoManager(self)
        self._bookings: list[Booking] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)

        layout.addWidget(QLabel("Vorgänge", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Anfragen, Buchungen und ausgecheckte Aufenthalte verwalten",
                objectName="PageSubtitle",
            )
        )
        self.expired_reservations = QLabel()
        self.expired_reservations.setObjectName("StatusBadge")
        self.expired_reservations.setWordWrap(True)
        layout.addWidget(self.expired_reservations)

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Vorgang, Kunde, Gast oder Unterkunft suchen …")
        self.search.setClearButtonEnabled(True)
        self.new_button = QPushButton("+ Neuer Vorgang")
        self.new_button.setProperty("primary", True)
        self.edit_button = QPushButton("Bearbeiten")
        self.delete_button = QPushButton("Endgültig löschen")
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.delete_button)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.new_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            [
                "Nummer",
                "Art",
                "Anreise",
                "Abreise",
                "Unterkunft",
                "Kunde",
                "Gast",
                "Gesamtpreis",
            ]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in (0, 1, 2, 3, 7):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (4, 5, 6):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Noch keine Vorgänge vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.new_button.clicked.connect(lambda: self._create_booking())
        self.copy_action = QAction("Buchung kopieren", self.table)
        self.copy_action.setShortcut("Ctrl+D")
        self.copy_action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.copy_action.setShortcutVisibleInContextMenu(True)
        self.copy_action.triggered.connect(self._copy_booking)
        self.table.addAction(self.copy_action)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._copy_menu)
        self.edit_button.clicked.connect(self._edit_booking)
        self.delete_button.clicked.connect(self._delete_booking)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_booking())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._bookings = self.service.list_bookings()
        expired = [item for item in self._bookings if self._reservation_is_expired(item)]
        if expired:
            numbers = ", ".join(item.booking_number for item in expired)
            self.expired_reservations.setText(
                f"Reservierungsfrist abgelaufen: {numbers}. "
                "Bitte prüfen und bei Bedarf manuell stornieren."
            )
        self.expired_reservations.setVisible(bool(expired))
        self.table.setRowCount(len(self._bookings))
        for row, booking in enumerate(self._bookings):
            status_label = STATUS_LABELS.get(booking.status, booking.status)
            if self._reservation_is_expired(booking):
                status_label += " · Frist abgelaufen"
            values = (
                booking.booking_number,
                status_label,
                booking.arrival_date.strftime("%d.%m.%Y"),
                booking.departure_date.strftime("%d.%m.%Y"),
                f"{booking.apartment.code} – {booking.apartment.name}",
                booking.customer.display_name,
                booking.guest_name or "",
                f"{booking.total_gross:.2f} €".replace(".", ","),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, booking.id)
                if column == 7:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, item)
        self._apply_filter()
        self._update_actions()

    @staticmethod
    def _reservation_is_expired(booking: Booking) -> bool:
        expires_at = booking.reservation_expires_at
        if booking.status != "reserved" or expires_at is None:
            return False
        now = datetime.now(expires_at.tzinfo) if expires_at.tzinfo else datetime.now()
        return expires_at < now

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        for row, booking in enumerate(self._bookings):
            haystack = " ".join(
                (
                    booking.booking_number,
                    STATUS_LABELS.get(booking.status, booking.status),
                    booking.apartment.code,
                    booking.apartment.name,
                    booking.customer.customer_number,
                    booking.customer.display_name,
                    booking.guest_name or "",
                )
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.empty_label.setVisible(visible_rows == 0)

    def _selected_id(self) -> int | None:
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_actions(self) -> None:
        selected = self._selected_id() is not None
        self.edit_button.setEnabled(selected)
        self.copy_action.setEnabled(selected)
        self.delete_button.setEnabled(selected)

    def _active_assignments(self) -> tuple[list[Apartment], list[Customer]]:
        return self.apartment_service.list_apartments(), self.customer_service.list_customers()

    def _copy_menu(self, point) -> None:
        row = self.table.rowAt(point.y())
        if row >= 0:
            self.table.setCurrentCell(row, 0)
            menu = QMenu(self.table)
            menu.addAction(self.copy_action)
            menu.exec(self.table.viewport().mapToGlobal(point))

    def _copy_booking(self) -> None:
        booking_id = self._selected_id()
        if booking_id is not None:
            original = self.service.get_booking(booking_id)
            if original is not None:
                self._create_booking(original)

    def _create_booking(self, original: Booking | None = None) -> None:
        apartments, customers = self._active_assignments()
        if not apartments:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine aktive Unterkunft anlegen.",
            )
            return
        dialog = BookingDialog(self.session_factory, apartments, customers, parent=self)
        if original is not None:
            dialog.prefill_copy(original)
        if dialog.exec() == BookingDialog.DialogCode.Accepted:
            try:
                data = dialog.booking_data()
                booking = self.service.create_booking(data)
                self.undo_manager.push_applied(
                    CreateBookingCommand(
                        self.service,
                        data,
                        booking.id,
                        booking.booking_number,
                        f"Vorgang {booking.booking_number} angelegt",
                    )
                )
                dialog.invoice_after_save(booking.id)
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_booking(self) -> None:
        booking_id = self._selected_id()
        if booking_id is None:
            return
        booking = self.service.get_booking(booking_id)
        if booking is None:
            QMessageBox.warning(self, "Nicht gefunden", "Der Vorgang existiert nicht mehr.")
            self.refresh()
            return
        apartments, customers = self._active_assignments()
        self._include_current(apartments, booking.apartment)
        self._include_current(customers, booking.customer)
        dialog = BookingDialog(self.session_factory, apartments, customers, booking, self)
        result = dialog.exec()
        if result == DELETED_RESULT:
            self.refresh()
        elif result == BookingDialog.DialogCode.Accepted:
            try:
                before = BookingService.data_from_booking(booking)
                after = dialog.booking_data()
                self.service.update_booking(booking_id, after)
                self.undo_manager.push_applied(
                    UpdateBookingCommand(
                        self.service,
                        booking_id,
                        before,
                        after,
                        f"Vorgang {booking.booking_number} geändert",
                    )
                )
                dialog.invoice_after_save(booking.id)
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _delete_booking(self) -> None:
        booking_id = self._selected_id()
        if booking_id is None:
            return
        booking = self.service.get_booking(booking_id)
        if booking is None:
            QMessageBox.warning(self, "Nicht gefunden", "Der Vorgang existiert nicht mehr.")
            self.refresh()
            return
        if (
            QMessageBox.warning(
                self,
                "Vorgang endgültig löschen",
                f"Der Vorgang {booking.booking_number} wird dauerhaft gelöscht. "
                "Die Vorgangsnummer wird nicht erneut vergeben. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_booking(booking_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))

    @staticmethod
    def _include_current(items: list[Assignment], current: Assignment) -> None:
        if all(item.id != current.id for item in items):
            items.append(current)
