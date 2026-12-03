from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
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

from vermview.models import Customer
from vermview.services.customer_service import CustomerData, CustomerService
from vermview.services.undo_service import (
    CallbackCommand,
    CreateEntityCommand,
    UndoManager,
    data_from_model,
)
from vermview.ui.customer_dialog import CustomerDialog


class CustomerPage(QWidget):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        undo_manager: UndoManager | None = None,
    ) -> None:
        super().__init__()
        self.service = CustomerService(session_factory)
        self.undo_manager = undo_manager or UndoManager(self)
        self._customers: list[Customer] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)

        layout.addWidget(QLabel("Kunden", objectName="PageTitle"))
        layout.addWidget(
            QLabel("Kontakt- und Rechnungsdaten verwalten", objectName="PageSubtitle")
        )

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Kunden suchen …")
        self.search.setClearButtonEnabled(True)
        self.show_archived = QCheckBox("Archivierte anzeigen")
        self.new_button = QPushButton("+ Neuer Kunde")
        self.new_button.setProperty("primary", True)
        self.edit_button = QPushButton("Bearbeiten")
        self.archive_button = QPushButton("Archivieren")
        self.reactivate_button = QPushButton("Reaktivieren")
        self.delete_button = QPushButton("Endgültig löschen")
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.show_archived)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.archive_button)
        toolbar.addWidget(self.reactivate_button)
        toolbar.addWidget(self.delete_button)
        toolbar.addWidget(self.new_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Nummer", "Name", "Telefon", "E-Mail", "Ort", "Status"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Noch keine Kunden vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.show_archived.toggled.connect(self.refresh)
        self.new_button.clicked.connect(self._create_customer)
        self.edit_button.clicked.connect(self._edit_customer)
        self.archive_button.clicked.connect(self._archive_customer)
        self.reactivate_button.clicked.connect(self._reactivate_customer)
        self.delete_button.clicked.connect(self._delete_customer)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_customer())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._customers = self.service.list_customers(
            include_archived=self.show_archived.isChecked()
        )
        self.table.setRowCount(len(self._customers))
        for row, customer in enumerate(self._customers):
            values = (
                customer.customer_number,
                customer.display_name,
                customer.phone or customer.mobile or "",
                customer.email or "",
                customer.city or "",
                "Aktiv" if customer.is_active else "Archiviert",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, customer.id)
                self.table.setItem(row, column, item)
        self._apply_filter()
        self.empty_label.setVisible(not self._customers)
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        for row, customer in enumerate(self._customers):
            haystack = " ".join(
                part
                for part in (
                    customer.customer_number,
                    customer.display_name,
                    customer.email,
                    customer.phone,
                    customer.mobile,
                    customer.city,
                )
                if part
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.empty_label.setVisible(visible_rows == 0)

    def _selected_customer_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_actions(self) -> None:
        customer_id = self._selected_customer_id()
        customer = next((item for item in self._customers if item.id == customer_id), None)
        selected = customer is not None
        self.edit_button.setEnabled(selected)
        self.archive_button.setEnabled(bool(customer and customer.is_active))
        self.reactivate_button.setEnabled(bool(customer and not customer.is_active))
        self.delete_button.setEnabled(selected)

    def _create_customer(self) -> None:
        dialog = CustomerDialog(parent=self)
        if dialog.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                data = dialog.customer_data()
                customer = self.service.create_customer(data)
                self.undo_manager.push_applied(
                    CreateEntityCommand(
                        f"Kunde {customer.customer_number} angelegt",
                        lambda data=data: self.service.create_customer(data),
                        self.service.delete_customer,
                        customer.id,
                    )
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_customer(self) -> None:
        customer_id = self._selected_customer_id()
        if customer_id is None:
            return
        customer = self.service.get_customer(customer_id)
        if customer is None:
            QMessageBox.warning(self, "Nicht gefunden", "Der Kunde existiert nicht mehr.")
            self.refresh()
            return
        dialog = CustomerDialog(customer, self)
        if dialog.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                before = data_from_model(CustomerData, customer)
                after = dialog.customer_data()
                self.service.update_customer(customer_id, after)
                self.undo_manager.push_applied(
                    CallbackCommand(
                        f"Kunde {customer.customer_number} geändert",
                        lambda: self.service.update_customer(customer_id, before),
                        lambda: self.service.update_customer(customer_id, after),
                    )
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _archive_customer(self) -> None:
        customer_id = self._selected_customer_id()
        if customer_id is None:
            return
        if (
            QMessageBox.question(
                self,
                "Kunden archivieren",
                "Soll der ausgewählte Kunde archiviert werden?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.archive_customer(customer_id)
            self.undo_manager.push_applied(
                CallbackCommand(
                    "Kunde archiviert",
                    lambda: self.service.reactivate_customer(customer_id),
                    lambda: self.service.archive_customer(customer_id),
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Archivieren fehlgeschlagen", str(error))

    def _reactivate_customer(self) -> None:
        customer_id = self._selected_customer_id()
        if customer_id is None:
            return
        try:
            self.service.reactivate_customer(customer_id)
            self.undo_manager.push_applied(
                CallbackCommand(
                    "Kunde reaktiviert",
                    lambda: self.service.archive_customer(customer_id),
                    lambda: self.service.reactivate_customer(customer_id),
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Reaktivieren fehlgeschlagen", str(error))

    def _delete_customer(self) -> None:
        customer_id = self._selected_customer_id()
        if customer_id is None:
            return
        if (
            QMessageBox.warning(
                self,
                "Kunden endgültig löschen",
                "Der Kunde wird dauerhaft gelöscht. Sobald Vorgänge mit ihm verknüpft sind, ist "
                "dies nicht mehr möglich. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_customer(customer_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
