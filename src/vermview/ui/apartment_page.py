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

from vermview.models import Apartment
from vermview.services.owner_service import OwnerService
from vermview.services.property_apartment_service import (
    ApartmentData,
    ApartmentService,
    PropertyService,
    is_unassigned_owner,
    is_unassigned_property,
)
from vermview.services.undo_service import (
    CallbackCommand,
    CreateEntityCommand,
    UndoManager,
    data_from_model,
)
from vermview.ui.apartment_dialog import ApartmentDialog


class ApartmentPage(QWidget):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        undo_manager: UndoManager | None = None,
    ) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.service = ApartmentService(session_factory)
        self.owner_service = OwnerService(session_factory)
        self.property_service = PropertyService(session_factory)
        self.undo_manager = undo_manager or UndoManager(self)
        self._apartments: list[Apartment] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Unterkünfte", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Wohnungen, Apartments und andere vermietbare Einheiten",
                objectName="PageSubtitle",
            )
        )

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Unterkunft suchen …")
        self.search.setClearButtonEnabled(True)
        self.show_archived = QCheckBox("Archivierte anzeigen")
        self.new_button = QPushButton("+ Neue Unterkunft")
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

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["Code", "Name", "Objekt", "Eigentümer", "Größe", "Gäste", "Farbe", "Status"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in (0, 4, 5, 6, 7):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Noch keine Unterkünfte vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.show_archived.toggled.connect(self.refresh)
        self.new_button.clicked.connect(self._create_apartment)
        self.edit_button.clicked.connect(self._edit_apartment)
        self.archive_button.clicked.connect(self._archive_apartment)
        self.reactivate_button.clicked.connect(self._reactivate_apartment)
        self.delete_button.clicked.connect(self._delete_apartment)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_apartment())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._apartments = self.service.list_apartments(
            include_archived=self.show_archived.isChecked()
        )
        self.table.setRowCount(len(self._apartments))
        for row, apartment in enumerate(self._apartments):
            values = (
                apartment.code,
                apartment.name,
                "" if is_unassigned_property(apartment.property) else apartment.property.name,
                "" if is_unassigned_owner(apartment.owner) else apartment.owner.display_name,
                f"{apartment.size_sqm:g} m²" if apartment.size_sqm is not None else "",
                str(apartment.max_guests),
                apartment.color,
                "Aktiv" if apartment.is_active else "Archiviert",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, apartment.id)
                if column == 6:
                    item.setBackground(Qt.GlobalColor.transparent)
                    item.setForeground(Qt.GlobalColor.black)
                self.table.setItem(row, column, item)
        self._apply_filter()
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        for row, apartment in enumerate(self._apartments):
            haystack = " ".join(
                (
                    apartment.code,
                    apartment.name,
                    "" if is_unassigned_property(apartment.property) else apartment.property.name,
                    "" if is_unassigned_owner(apartment.owner) else apartment.owner.display_name,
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
        apartment_id = self._selected_id()
        apartment = next((item for item in self._apartments if item.id == apartment_id), None)
        selected = apartment is not None
        self.edit_button.setEnabled(selected)
        self.archive_button.setEnabled(bool(apartment and apartment.is_active))
        self.reactivate_button.setEnabled(bool(apartment and not apartment.is_active))
        self.delete_button.setEnabled(selected)

    def _active_assignments(self):
        return self.owner_service.list_owners(), self.property_service.list_properties()

    def _create_apartment(self) -> None:
        owners, properties = self._active_assignments()
        dialog = ApartmentDialog(self.session_factory, owners, properties, parent=self)
        if dialog.exec() == ApartmentDialog.DialogCode.Accepted:
            try:
                data = dialog.apartment_data()
                apartment = self.service.create_apartment(data)
                self.undo_manager.push_applied(
                    CreateEntityCommand(
                        f"Unterkunft {apartment.code} angelegt",
                        lambda data=data: self.service.create_apartment(data),
                        self.service.delete_apartment,
                        apartment.id,
                    )
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_apartment(self) -> None:
        apartment_id = self._selected_id()
        if apartment_id is None:
            return
        apartment = self.service.get_apartment(apartment_id)
        if apartment is None:
            QMessageBox.warning(self, "Nicht gefunden", "Die Unterkunft existiert nicht mehr.")
            self.refresh()
            return
        owners, properties = self._active_assignments()
        if not is_unassigned_owner(apartment.owner) and all(
            item.id != apartment.owner.id for item in owners
        ):
            owners.append(apartment.owner)
        if not is_unassigned_property(apartment.property) and all(
            item.id != apartment.property.id for item in properties
        ):
            properties.append(apartment.property)
        dialog = ApartmentDialog(self.session_factory, owners, properties, apartment, self)
        if dialog.exec() == ApartmentDialog.DialogCode.Accepted:
            try:
                before = data_from_model(ApartmentData, apartment)
                after = dialog.apartment_data()
                self.service.update_apartment(apartment_id, after)
                self.undo_manager.push_applied(
                    CallbackCommand(
                        f"Unterkunft {apartment.code} geändert",
                        lambda: self.service.update_apartment(apartment_id, before),
                        lambda: self.service.update_apartment(apartment_id, after),
                    )
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _archive_apartment(self) -> None:
        apartment_id = self._selected_id()
        if apartment_id is None:
            return
        if (
            QMessageBox.question(
                self,
                "Unterkunft archivieren",
                "Soll die ausgewählte Unterkunft archiviert werden?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.archive_apartment(apartment_id)
            self.undo_manager.push_applied(
                CallbackCommand(
                    "Unterkunft archiviert",
                    lambda: self.service.reactivate_apartment(apartment_id),
                    lambda: self.service.archive_apartment(apartment_id),
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Archivieren fehlgeschlagen", str(error))

    def _reactivate_apartment(self) -> None:
        apartment_id = self._selected_id()
        if apartment_id is None:
            return
        try:
            self.service.reactivate_apartment(apartment_id)
            self.undo_manager.push_applied(
                CallbackCommand(
                    "Unterkunft reaktiviert",
                    lambda: self.service.archive_apartment(apartment_id),
                    lambda: self.service.reactivate_apartment(apartment_id),
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Reaktivieren fehlgeschlagen", str(error))

    def _delete_apartment(self) -> None:
        apartment_id = self._selected_id()
        if apartment_id is None:
            return
        if (
            QMessageBox.warning(
                self,
                "Unterkunft endgültig löschen",
                "Die Unterkunft wird dauerhaft gelöscht. Sobald Buchungen, Sperrzeiten oder "
                "Rechnungen vorhanden sind, ist dies nicht mehr zulässig. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_apartment(apartment_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
