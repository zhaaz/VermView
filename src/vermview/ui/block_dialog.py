from __future__ import annotations

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from vermview.models import Apartment, ApartmentBlock
from vermview.services.block_service import BlockData
from vermview.ui.date_input import DateInput

REASON_OPTIONS = (
    ("Reinigung", "cleaning"),
    ("Reparatur / Wartung", "maintenance"),
    ("Eigennutzung", "owner_use"),
    ("Sonstiges", "other"),
)


class BlockDialog(QDialog):
    def __init__(
        self,
        apartments: list[Apartment],
        block: ApartmentBlock | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.block = block
        self.setWindowTitle("Sperrzeit bearbeiten" if block else "Sperrzeit anlegen")
        self.setMinimumWidth(580)
        self._build_ui(apartments)
        if block is not None:
            self._load_block(block)

    def _build_ui(self, apartments: list[Apartment]) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)
        layout.addWidget(QLabel(self.windowTitle(), objectName="DialogTitle"))

        details = QGroupBox("Sperrzeit")
        form = QFormLayout(details)
        self.apartment = QComboBox()
        for item in apartments:
            self.apartment.addItem(f"{item.code} – {item.name}", item.id)
        self.start_date = DateInput(QDate.currentDate())
        self.end_date = DateInput(QDate.currentDate())
        self.reason = QComboBox()
        for label, value in REASON_OPTIONS:
            self.reason.addItem(label, value)
        form.addRow("Unterkunft*", self.apartment)
        form.addRow("Beginn*", self.start_date)
        form.addRow("Ende*", self.end_date)
        form.addRow("Grund*", self.reason)
        layout.addWidget(details)

        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Interne Notiz zur Sperrzeit")
        self.notes.setMaximumHeight(100)
        layout.addWidget(self.notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_block(self, block: ApartmentBlock) -> None:
        self._select(self.apartment, block.apartment_id)
        self._select(self.reason, block.reason)
        self.start_date.setDate(
            QDate(block.start_date.year, block.start_date.month, block.start_date.day)
        )
        self.end_date.setDate(QDate(block.end_date.year, block.end_date.month, block.end_date.day))
        self.notes.setPlainText(block.notes or "")

    @staticmethod
    def _select(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _validate_and_accept(self) -> None:
        if self.apartment.currentData() is None:
            self._validation_error("Bitte zuerst eine aktive Unterkunft anlegen.", self.apartment)
            return
        if not self.start_date.date().isValid():
            self._validation_error("Bitte den Beginn als TT.MM.JJJJ eingeben.", self.start_date)
            return
        if not self.end_date.date().isValid():
            self._validation_error("Bitte das Ende als TT.MM.JJJJ eingeben.", self.end_date)
            return
        if self.start_date.date() > self.end_date.date():
            self._validation_error("Das Ende darf nicht vor dem Beginn liegen.", self.end_date)
            return
        self.accept()

    def _validation_error(self, message: str, field: QWidget) -> None:
        QMessageBox.warning(self, "Eingabe prüfen", message)
        field.setFocus()

    def block_data(self) -> BlockData:
        return BlockData(
            apartment_id=self.apartment.currentData(),
            start_date=self.start_date.date().toPython(),
            end_date=self.end_date.date().toPython(),
            reason=self.reason.currentData(),
            notes=self.notes.toPlainText().strip() or None,
        )
