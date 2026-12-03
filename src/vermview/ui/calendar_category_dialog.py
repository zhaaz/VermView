from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from vermview.models import CalendarCategory
from vermview.services.calendar_category_service import (
    CalendarCategoryData,
    CalendarCategoryService,
)


class CalendarCategoryDialog(QDialog):
    def __init__(
        self, service: CalendarCategoryService, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.service = service
        self._categories: list[CalendarCategory] = []
        self._color = "#2563EB"
        self.setWindowTitle("Kalenderkategorien")
        self.resize(650, 430)
        layout = QHBoxLayout(self)
        self.list = QListWidget()
        layout.addWidget(self.list, 1)
        editor = QVBoxLayout()
        form = QFormLayout()
        self.name = QLineEdit()
        self.symbol = QLineEdit()
        self.symbol.setMaxLength(12)
        self.color_button = QPushButton()
        self.blocks = QCheckBox("blockiert die Unterkunft")
        self.active = QCheckBox("aktiv")
        form.addRow("Bezeichnung*", self.name)
        form.addRow("Symbol/Emoji", self.symbol)
        form.addRow("Farbe", self.color_button)
        form.addRow("Verhalten", self.blocks)
        form.addRow("Sichtbarkeit", self.active)
        editor.addLayout(form)
        actions = QHBoxLayout()
        self.new_button = QPushButton("Neu")
        self.save_button = QPushButton("Speichern")
        self.deactivate_button = QPushButton("Deaktivieren")
        actions.addWidget(self.new_button)
        actions.addWidget(self.save_button)
        actions.addWidget(self.deactivate_button)
        editor.addLayout(actions)
        editor.addStretch(1)
        editor.addWidget(
            QLabel(
                "Systemkategorien können angepasst oder deaktiviert werden; "
                "vorhandene Daten bleiben erhalten."
            )
        )
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        editor.addWidget(buttons)
        layout.addLayout(editor, 2)
        self.list.currentRowChanged.connect(self._load_selected)
        self.color_button.clicked.connect(self._choose_color)
        self.new_button.clicked.connect(self._new)
        self.save_button.clicked.connect(self._save)
        self.deactivate_button.clicked.connect(self._deactivate)
        self._refresh()

    def _refresh(self) -> None:
        self._categories = self.service.list_categories(include_inactive=True)
        self.list.clear()
        for category in self._categories:
            state = "" if category.is_active else " (inaktiv)"
            self.list.addItem(f"{category.symbol or '•'}  {category.name}{state}")
        if self._categories:
            self.list.setCurrentRow(0)
        else:
            self._new()

    def _load_selected(self, row: int) -> None:
        if not 0 <= row < len(self._categories):
            return
        category = self._categories[row]
        self.name.setText(category.name)
        self.symbol.setText(category.symbol or "")
        self.blocks.setChecked(category.blocks_availability)
        self.active.setChecked(category.is_active)
        self._set_color(category.color)

    def _new(self) -> None:
        self.list.setCurrentRow(-1)
        self.name.clear()
        self.symbol.clear()
        self.blocks.setChecked(True)
        self.active.setChecked(True)
        self._set_color("#2563EB")
        self.name.setFocus()

    def _choose_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._color), self, "Farbe auswählen")
        if color.isValid():
            self._set_color(color.name())

    def _set_color(self, color: str) -> None:
        self._color = color
        self.color_button.setText(color)
        self.color_button.setStyleSheet(f"background: {color}; color: white;")

    def _data(self) -> CalendarCategoryData:
        return CalendarCategoryData(
            name=self.name.text().strip(),
            color=self._color,
            symbol=self.symbol.text().strip() or None,
            blocks_availability=self.blocks.isChecked(),
            is_active=self.active.isChecked(),
        )

    def _save(self) -> None:
        try:
            row = self.list.currentRow()
            if 0 <= row < len(self._categories):
                self.service.update_category(self._categories[row].id, self._data())
            else:
                self.service.create_category(self._data())
            self._refresh()
        except Exception as error:
            QMessageBox.warning(self, "Kategorie nicht gespeichert", str(error))

    def _deactivate(self) -> None:
        row = self.list.currentRow()
        if not 0 <= row < len(self._categories):
            return
        try:
            self.service.deactivate_category(self._categories[row].id)
            self._refresh()
        except Exception as error:
            QMessageBox.warning(self, "Kategorie nicht geändert", str(error))
