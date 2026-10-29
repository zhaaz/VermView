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

from vermview.models import Owner
from vermview.services.owner_service import OwnerService
from vermview.ui.owner_dialog import OwnerDialog


class OwnerPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.service = OwnerService(session_factory)
        self._owners: list[Owner] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)

        layout.addWidget(QLabel("Eigentümer", objectName="PageTitle"))
        layout.addWidget(
            QLabel("Kontaktdaten und Apartment-Eigentümer verwalten", objectName="PageSubtitle")
        )

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Eigentümer suchen …")
        self.search.setClearButtonEnabled(True)
        self.show_archived = QCheckBox("Archivierte anzeigen")
        self.new_button = QPushButton("+ Neuer Eigentümer")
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

        self.empty_label = QLabel("Noch keine Eigentümer vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.show_archived.toggled.connect(self.refresh)
        self.new_button.clicked.connect(self._create_owner)
        self.edit_button.clicked.connect(self._edit_owner)
        self.archive_button.clicked.connect(self._archive_owner)
        self.reactivate_button.clicked.connect(self._reactivate_owner)
        self.delete_button.clicked.connect(self._delete_owner)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_owner())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._owners = self.service.list_owners(include_archived=self.show_archived.isChecked())
        self.table.setRowCount(len(self._owners))
        for row, owner in enumerate(self._owners):
            values = (
                owner.owner_number,
                owner.display_name,
                owner.phone or owner.mobile or "",
                owner.email or "",
                owner.city or "",
                "Aktiv" if owner.is_active else "Archiviert",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, owner.id)
                self.table.setItem(row, column, item)
        self._apply_filter()
        self.empty_label.setVisible(not self._owners)
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        for row, owner in enumerate(self._owners):
            haystack = " ".join(
                part
                for part in (
                    owner.owner_number,
                    owner.display_name,
                    owner.email,
                    owner.phone,
                    owner.mobile,
                    owner.city,
                )
                if part
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.empty_label.setVisible(visible_rows == 0)

    def _selected_owner_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_actions(self) -> None:
        owner_id = self._selected_owner_id()
        owner = next((item for item in self._owners if item.id == owner_id), None)
        selected = owner is not None
        self.edit_button.setEnabled(selected)
        self.archive_button.setEnabled(bool(owner and owner.is_active))
        self.reactivate_button.setEnabled(bool(owner and not owner.is_active))
        self.delete_button.setEnabled(selected)

    def _create_owner(self) -> None:
        dialog = OwnerDialog(parent=self)
        if dialog.exec() == OwnerDialog.DialogCode.Accepted:
            try:
                self.service.create_owner(dialog.owner_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_owner(self) -> None:
        owner_id = self._selected_owner_id()
        if owner_id is None:
            return
        owner = self.service.get_owner(owner_id)
        if owner is None:
            QMessageBox.warning(self, "Nicht gefunden", "Der Eigentümer existiert nicht mehr.")
            self.refresh()
            return
        dialog = OwnerDialog(owner, self)
        if dialog.exec() == OwnerDialog.DialogCode.Accepted:
            try:
                self.service.update_owner(owner_id, dialog.owner_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _archive_owner(self) -> None:
        owner_id = self._selected_owner_id()
        if owner_id is None:
            return
        if (
            QMessageBox.question(
                self,
                "Eigentümer archivieren",
                "Soll der ausgewählte Eigentümer archiviert werden?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.archive_owner(owner_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Archivieren fehlgeschlagen", str(error))

    def _reactivate_owner(self) -> None:
        owner_id = self._selected_owner_id()
        if owner_id is None:
            return
        try:
            self.service.reactivate_owner(owner_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Reaktivieren fehlgeschlagen", str(error))

    def _delete_owner(self) -> None:
        owner_id = self._selected_owner_id()
        if owner_id is None:
            return
        if (
            QMessageBox.warning(
                self,
                "Eigentümer endgültig löschen",
                "Der Eigentümer wird dauerhaft gelöscht. Dies ist nur möglich, wenn kein aktives "
                "oder archiviertes Apartment zugeordnet ist. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_owner(owner_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))

