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

from vermview.models import Property
from vermview.services.property_apartment_service import PropertyService
from vermview.ui.property_dialog import PropertyDialog


class PropertyPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.service = PropertyService(session_factory)
        self._properties: list[Property] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Objekte", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Standorte, Anschriften und Gastinformationen verwalten",
                objectName="PageSubtitle",
            )
        )

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Objekt suchen …")
        self.search.setClearButtonEnabled(True)
        self.show_archived = QCheckBox("Archivierte anzeigen")
        self.new_button = QPushButton("+ Neues Objekt")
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

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Code", "Name", "Anschrift", "Ort", "Status"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Noch keine Objekte vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.show_archived.toggled.connect(self.refresh)
        self.new_button.clicked.connect(self._create_property)
        self.edit_button.clicked.connect(self._edit_property)
        self.archive_button.clicked.connect(self._archive_property)
        self.reactivate_button.clicked.connect(self._reactivate_property)
        self.delete_button.clicked.connect(self._delete_property)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_property())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._properties = self.service.list_properties(
            include_archived=self.show_archived.isChecked()
        )
        self.table.setRowCount(len(self._properties))
        for row, property_item in enumerate(self._properties):
            values = (
                property_item.code,
                property_item.name,
                f"{property_item.street} {property_item.house_number}",
                f"{property_item.postal_code} {property_item.city}",
                "Aktiv" if property_item.is_active else "Archiviert",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, property_item.id)
                self.table.setItem(row, column, item)
        self._apply_filter()
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        for row, property_item in enumerate(self._properties):
            haystack = " ".join(
                (
                    property_item.code,
                    property_item.name,
                    property_item.street,
                    property_item.postal_code,
                    property_item.city,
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
        property_id = self._selected_id()
        property_item = next(
            (item for item in self._properties if item.id == property_id), None
        )
        selected = property_item is not None
        self.edit_button.setEnabled(selected)
        self.archive_button.setEnabled(bool(property_item and property_item.is_active))
        self.reactivate_button.setEnabled(bool(property_item and not property_item.is_active))
        self.delete_button.setEnabled(selected)

    def _create_property(self) -> None:
        dialog = PropertyDialog(parent=self)
        if dialog.exec() == PropertyDialog.DialogCode.Accepted:
            try:
                self.service.create_property(dialog.property_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_property(self) -> None:
        property_id = self._selected_id()
        if property_id is None:
            return
        property_item = self.service.get_property(property_id)
        if property_item is None:
            QMessageBox.warning(self, "Nicht gefunden", "Das Objekt existiert nicht mehr.")
            self.refresh()
            return
        dialog = PropertyDialog(property_item, self)
        if dialog.exec() == PropertyDialog.DialogCode.Accepted:
            try:
                self.service.update_property(property_id, dialog.property_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _archive_property(self) -> None:
        property_id = self._selected_id()
        if property_id is None:
            return
        if (
            QMessageBox.question(
                self, "Objekt archivieren", "Soll das ausgewählte Objekt archiviert werden?"
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.archive_property(property_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Archivieren fehlgeschlagen", str(error))

    def _reactivate_property(self) -> None:
        property_id = self._selected_id()
        if property_id is None:
            return
        try:
            self.service.reactivate_property(property_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Reaktivieren fehlgeschlagen", str(error))

    def _delete_property(self) -> None:
        property_id = self._selected_id()
        if property_id is None:
            return
        if (
            QMessageBox.warning(
                self,
                "Objekt endgültig löschen",
                "Das Objekt wird dauerhaft gelöscht. Dies ist nur möglich, wenn es keine aktiven "
                "oder archivierten Apartments enthält. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_property(property_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
