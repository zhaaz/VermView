from __future__ import annotations

from PySide6.QtCore import Qt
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

from vermview.models import Apartment, ApartmentBlock
from vermview.services.block_service import BlockService
from vermview.services.property_apartment_service import ApartmentService
from vermview.ui.block_dialog import REASON_OPTIONS, BlockDialog

REASON_LABELS = dict((value, label) for label, value in REASON_OPTIONS)


class OccupancyPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.service = BlockService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self._blocks: list[ApartmentBlock] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Belegung", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Apartment-Sperrzeiten verwalten; die Kalenderansicht folgt im nächsten Schritt",
                objectName="PageSubtitle",
            )
        )

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Sperrzeit oder Apartment suchen …")
        self.search.setClearButtonEnabled(True)
        self.new_button = QPushButton("+ Neue Sperrzeit")
        self.new_button.setProperty("primary", True)
        self.edit_button = QPushButton("Bearbeiten")
        self.delete_button = QPushButton("Löschen")
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.edit_button)
        toolbar.addWidget(self.delete_button)
        toolbar.addWidget(self.new_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Apartment", "Beginn", "Ende", "Grund", "Notiz"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (0, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)

        self.empty_label = QLabel("Noch keine Sperrzeiten vorhanden.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.search.textChanged.connect(self._apply_filter)
        self.new_button.clicked.connect(self._create_block)
        self.edit_button.clicked.connect(self._edit_block)
        self.delete_button.clicked.connect(self._delete_block)
        self.table.itemDoubleClicked.connect(lambda _item: self._edit_block())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._blocks = self.service.list_blocks()
        self.table.setRowCount(len(self._blocks))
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
                self.table.setItem(row, column, item)
        self._apply_filter()
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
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
        self.delete_button.setEnabled(selected)

    def _active_apartments(self) -> list[Apartment]:
        return self.apartment_service.list_apartments()

    def _create_block(self) -> None:
        apartments = self._active_apartments()
        if not apartments:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens ein aktives Apartment anlegen.",
            )
            return
        dialog = BlockDialog(apartments, parent=self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.service.create_block(dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_block(self) -> None:
        block_id = self._selected_id()
        if block_id is None:
            return
        block = self.service.get_block(block_id)
        if block is None:
            QMessageBox.warning(self, "Nicht gefunden", "Die Sperrzeit existiert nicht mehr.")
            self.refresh()
            return
        apartments = self._active_apartments()
        if all(item.id != block.apartment.id for item in apartments):
            apartments.append(block.apartment)
        dialog = BlockDialog(apartments, block, self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.service.update_block(block_id, dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _delete_block(self) -> None:
        block_id = self._selected_id()
        if block_id is None:
            return
        if (
            QMessageBox.question(
                self,
                "Sperrzeit löschen",
                "Soll die ausgewählte Sperrzeit gelöscht werden?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.delete_block(block_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
