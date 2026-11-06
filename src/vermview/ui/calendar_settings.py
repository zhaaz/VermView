from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True, slots=True)
class CalendarPreferences:
    show_week_numbers: bool = True
    show_months: bool = True
    show_years: bool = False
    highlight_weekends: bool = True
    highlight_today: bool = True
    hide_completed: bool = False
    day_width: int = 54
    offer_transparency: int = 35
    reservation_transparency: int = 35
    completed_transparency: int = 60


DAY_WIDTHS = (("Kompakt", 42), ("Normal", 54), ("Breit", 72))


def load_calendar_preferences() -> CalendarPreferences:
    defaults = CalendarPreferences()
    if QApplication.applicationName() != "VermView":
        return defaults
    settings = QSettings()
    settings.beginGroup("calendar")
    preferences = CalendarPreferences(
        show_week_numbers=settings.value(
            "show_week_numbers", defaults.show_week_numbers, type=bool
        ),
        show_months=settings.value("show_months", defaults.show_months, type=bool),
        show_years=settings.value("show_years", defaults.show_years, type=bool),
        highlight_weekends=settings.value(
            "highlight_weekends", defaults.highlight_weekends, type=bool
        ),
        highlight_today=settings.value(
            "highlight_today", defaults.highlight_today, type=bool
        ),
        hide_completed=settings.value("hide_completed", defaults.hide_completed, type=bool),
        day_width=int(settings.value("day_width", defaults.day_width)),
        offer_transparency=int(
            settings.value("offer_transparency", defaults.offer_transparency)
        ),
        reservation_transparency=int(
            settings.value("reservation_transparency", defaults.reservation_transparency)
        ),
        completed_transparency=int(
            settings.value("completed_transparency", defaults.completed_transparency)
        ),
    )
    settings.endGroup()
    return preferences


def save_calendar_preferences(preferences: CalendarPreferences) -> None:
    if QApplication.applicationName() != "VermView":
        return
    settings = QSettings()
    settings.beginGroup("calendar")
    for key, value in (
        ("show_week_numbers", preferences.show_week_numbers),
        ("show_months", preferences.show_months),
        ("show_years", preferences.show_years),
        ("highlight_weekends", preferences.highlight_weekends),
        ("highlight_today", preferences.highlight_today),
        ("hide_completed", preferences.hide_completed),
        ("day_width", preferences.day_width),
        ("offer_transparency", preferences.offer_transparency),
        ("reservation_transparency", preferences.reservation_transparency),
        ("completed_transparency", preferences.completed_transparency),
    ):
        settings.setValue(key, value)
    settings.endGroup()


class CalendarSettingsDialog(QDialog):
    def __init__(
        self,
        preferences: CalendarPreferences,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Kalenderdarstellung")
        self.setMinimumWidth(430)
        self._build_ui()
        self._load(preferences)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Kalenderdarstellung", objectName="DialogTitle"))

        header_group = QGroupBox("Kalenderkopf und Raster")
        header_layout = QVBoxLayout(header_group)
        self.show_week_numbers = QCheckBox("Kalenderwochen anzeigen")
        self.show_months = QCheckBox("Monate anzeigen")
        self.show_years = QCheckBox("Jahre anzeigen")
        self.highlight_weekends = QCheckBox("Wochenenden hervorheben")
        self.highlight_today = QCheckBox("Heutigen Tag markieren")
        self.hide_completed = QCheckBox("Abgeschlossene Vorgänge ausblenden")
        for field in (
            self.show_week_numbers,
            self.show_months,
            self.show_years,
            self.highlight_weekends,
            self.highlight_today,
            self.hide_completed,
        ):
            header_layout.addWidget(field)
        layout.addWidget(header_group)

        display_group = QGroupBox("Größe und Transparenz")
        display_form = QFormLayout(display_group)
        self.day_width = QComboBox()
        for label, width in DAY_WIDTHS:
            self.day_width.addItem(label, width)
        self.offer_transparency = self._transparency_field()
        self.reservation_transparency = self._transparency_field()
        self.completed_transparency = self._transparency_field()
        display_form.addRow("Tagesbreite", self.day_width)
        display_form.addRow("Angebot", self._percent_row(self.offer_transparency))
        display_form.addRow("Reservierung", self._percent_row(self.reservation_transparency))
        display_form.addRow("Abgeschlossen", self._percent_row(self.completed_transparency))
        layout.addWidget(display_group)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Übernehmen")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        reset = QPushButton("Standard wiederherstellen")
        buttons.addButton(reset, QDialogButtonBox.ButtonRole.ResetRole)
        reset.clicked.connect(lambda: self._load(CalendarPreferences()))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _transparency_field() -> QSpinBox:
        field = QSpinBox()
        field.setRange(0, 90)
        field.setSingleStep(5)
        return field

    @staticmethod
    def _percent_row(field: QSpinBox) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(field)
        row.addWidget(QLabel("% transparent"))
        row.addStretch(1)
        return row

    def _load(self, preferences: CalendarPreferences) -> None:
        self.show_week_numbers.setChecked(preferences.show_week_numbers)
        self.show_months.setChecked(preferences.show_months)
        self.show_years.setChecked(preferences.show_years)
        self.highlight_weekends.setChecked(preferences.highlight_weekends)
        self.highlight_today.setChecked(preferences.highlight_today)
        self.hide_completed.setChecked(preferences.hide_completed)
        self.day_width.setCurrentIndex(self.day_width.findData(preferences.day_width))
        self.offer_transparency.setValue(preferences.offer_transparency)
        self.reservation_transparency.setValue(preferences.reservation_transparency)
        self.completed_transparency.setValue(preferences.completed_transparency)

    def preferences(self) -> CalendarPreferences:
        return CalendarPreferences(
            show_week_numbers=self.show_week_numbers.isChecked(),
            show_months=self.show_months.isChecked(),
            show_years=self.show_years.isChecked(),
            highlight_weekends=self.highlight_weekends.isChecked(),
            highlight_today=self.highlight_today.isChecked(),
            hide_completed=self.hide_completed.isChecked(),
            day_width=self.day_width.currentData(),
            offer_transparency=self.offer_transparency.value(),
            reservation_transparency=self.reservation_transparency.value(),
            completed_transparency=self.completed_transparency.value(),
        )
