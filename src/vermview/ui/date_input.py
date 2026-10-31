from __future__ import annotations

from PySide6.QtCore import QDate, QTimer, Signal
from PySide6.QtGui import QFocusEvent
from PySide6.QtWidgets import (
    QCalendarWidget,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class _DateLineEdit(QLineEdit):
    def focusInEvent(self, event: QFocusEvent) -> None:  # noqa: N802
        super().focusInEvent(event)
        QTimer.singleShot(0, self.selectAll)


class DateInput(QWidget):
    dateChanged = Signal(QDate)

    def __init__(self, value: QDate | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = _DateLineEdit()
        self.editor.setInputMask("00.00.0000;_")
        self.editor.setAccessibleName("Datum im Format Tag Punkt Monat Punkt Jahr")
        self.editor.setMinimumWidth(118)
        self.calendar_button = QPushButton("▾")
        self.calendar_button.setFixedWidth(36)
        self.calendar_button.setToolTip("Datum im Kalender auswählen")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.editor, 1)
        layout.addWidget(self.calendar_button)
        self.setFocusProxy(self.editor)

        self.setDate(value or QDate.currentDate())
        self.editor.editingFinished.connect(self._emit_date)
        self.calendar_button.clicked.connect(self._open_calendar)

    def date(self) -> QDate:
        return QDate.fromString(self.editor.text(), "dd.MM.yyyy")

    def setDate(self, value: QDate) -> None:  # noqa: N802
        if value.isValid():
            self.editor.setText(value.toString("dd.MM.yyyy"))
            self.dateChanged.emit(value)

    def _emit_date(self) -> None:
        value = self.date()
        if value.isValid():
            self.dateChanged.emit(value)

    def _open_calendar(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Datum auswählen")
        layout = QVBoxLayout(dialog)
        calendar = QCalendarWidget()
        calendar.setGridVisible(True)
        current = self.date()
        calendar.setSelectedDate(current if current.isValid() else QDate.currentDate())
        layout.addWidget(calendar)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Übernehmen")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        calendar.activated.connect(lambda _date: dialog.accept())
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.setDate(calendar.selectedDate())
