from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from vermview.models import Apartment, CalendarCategory
from vermview.services.block_service import BlockData
from vermview.ui.date_input import DateInput

REASON_BY_CATEGORY = {
    "Reinigung": "cleaning",
    "Wartung": "maintenance",
    "Eigennutzung": "owner_use",
}


class CategoryBlockDialog(QDialog):
    def __init__(
        self,
        apartments: list[Apartment],
        categories: list[CalendarCategory],
        parent: QWidget | None = None,
        *,
        initial_apartment_id: int | None = None,
        initial_start: date | None = None,
        initial_end: date | None = None,
    ) -> None:
        super().__init__(parent)
        self.categories = categories
        self.setWindowTitle("Kalendereintrag anlegen")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Kalendereintrag", objectName="DialogTitle"))
        form = QFormLayout()
        self.apartment = QComboBox()
        for apartment in apartments:
            self.apartment.addItem(f"{apartment.code} – {apartment.name}", apartment.id)
        self.category = QComboBox()
        for category in categories:
            self.category.addItem(f"{category.symbol or '•'}  {category.name}", category.id)
        start = initial_start or date.today()
        end = initial_end or start
        self.start_date = DateInput(QDate(*start.timetuple()[:3]))
        self.end_date = DateInput(QDate(*end.timetuple()[:3]))
        self.notes = QPlainTextEdit()
        self.notes.setMaximumHeight(90)
        form.addRow("Unterkunft*", self.apartment)
        form.addRow("Kategorie*", self.category)
        form.addRow("Beginn*", self.start_date)
        form.addRow("Ende*", self.end_date)
        form.addRow("Notiz", self.notes)
        layout.addLayout(form)
        if initial_apartment_id is not None:
            index = self.apartment.findData(initial_apartment_id)
            if index >= 0:
                self.apartment.setCurrentIndex(index)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Anlegen")
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate(self) -> None:
        if self.apartment.currentData() is None or self.category.currentData() is None:
            QMessageBox.warning(self, "Eingabe prüfen", "Bitte Unterkunft und Kategorie wählen.")
            return
        if self.start_date.date() > self.end_date.date():
            QMessageBox.warning(
                self, "Eingabe prüfen", "Das Ende darf nicht vor dem Beginn liegen."
            )
            return
        self.accept()

    def block_data(self) -> BlockData:
        category = next(
            item for item in self.categories if item.id == self.category.currentData()
        )
        return BlockData(
            apartment_id=self.apartment.currentData(),
            start_date=self.start_date.date().toPython(),
            end_date=self.end_date.date().toPython(),
            reason=REASON_BY_CATEGORY.get(category.name, "other"),
            notes=self.notes.toPlainText().strip() or None,
            category_id=category.id,
        )
