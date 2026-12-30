from __future__ import annotations

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from vermview.ui.application_settings import (
    BOOKING_COLORS,
    ApplicationPreferences,
    load_application_preferences,
    load_booking_colors,
    save_application_preferences,
    save_booking_colors,
)
from vermview.ui.buttons import action_button
from vermview.ui.styles import APP_STYLESHEET, DARK_STYLESHEET, apply_theme


class SettingsPage(QWidget):
    preferences_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()
        self.refresh()
        self.dark_mode.toggled.connect(self._save)
        self.period.currentIndexChanged.connect(self._save)
        self.show_cancelled.toggled.connect(self._save)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(16)
        layout.addWidget(QLabel("Einstellungen", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Darstellung und persönliche Vorgaben für diesen Arbeitsplatz",
                objectName="PageSubtitle",
            )
        )

        appearance = QGroupBox("Darstellung")
        appearance_layout = QVBoxLayout(appearance)
        self.dark_mode = QCheckBox("Dark Mode verwenden")
        appearance_layout.addWidget(self.dark_mode)
        layout.addWidget(appearance)

        calendar = QGroupBox("Kalender")
        calendar_form = QFormLayout(calendar)
        calendar_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.period = QComboBox()
        for label, days in (
            ("4 Wochen", 28),
            ("6 Wochen", 42),
            ("8 Wochen", 56),
            ("1 Jahr", 365),
            ("2 Jahre", 730),
        ):
            self.period.addItem(label, days)
        self.show_cancelled = QCheckBox("Stornierte Vorgänge standardmäßig anzeigen")
        calendar_form.addRow("Standardansicht", self.period)
        calendar_form.addRow("", self.show_cancelled)
        layout.addWidget(calendar)

        colors = QGroupBox("Kalenderfarben")
        color_layout = QHBoxLayout(colors)
        self.color_buttons = {}
        for key, (label, _) in BOOKING_COLORS.items():
            button = action_button(label, "medium")
            button.clicked.connect(lambda checked=False, name=key: self._choose_color(name))
            self.color_buttons[key] = button
            color_layout.addWidget(button)
        color_layout.addStretch(1)
        layout.addWidget(colors)

        note = QLabel(
            "Änderungen werden sofort auf diesem Arbeitsplatz gespeichert.",
            objectName="MutedText",
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)

    def refresh(self) -> None:
        preferences = load_application_preferences()
        self.colors = load_booking_colors()
        for key in self.colors:
            self._update_color_button(key)
        with QSignalBlocker(self.dark_mode):
            self.dark_mode.setChecked(preferences.dark_mode)
        with QSignalBlocker(self.period):
            self.period.setCurrentIndex(
                max(0, self.period.findData(preferences.calendar_period_days))
            )
        with QSignalBlocker(self.show_cancelled):
            self.show_cancelled.setChecked(preferences.show_cancelled)

    def _save(self) -> None:
        preferences = ApplicationPreferences(
            dark_mode=self.dark_mode.isChecked(),
            calendar_period_days=int(self.period.currentData()),
            show_cancelled=self.show_cancelled.isChecked(),
        )
        save_application_preferences(preferences)
        save_booking_colors(self.colors)
        application = QApplication.instance()
        stylesheet = DARK_STYLESHEET if preferences.dark_mode else APP_STYLESHEET
        if application is not None and application.styleSheet() != stylesheet:
            apply_theme(application, preferences.dark_mode)
        self.preferences_changed.emit(preferences)

    def _choose_color(self, key: str) -> None:
        color = QColorDialog.getColor(QColor(self.colors[key]), self, "Kalenderfarbe wählen")
        if color.isValid():
            self.colors[key] = color.name()
            self._update_color_button(key)
            self._save()

    def _update_color_button(self, key: str) -> None:
        color = self.colors[key]
        self.color_buttons[key].setStyleSheet(f"border-bottom: 5px solid {color};")
        self.color_buttons[key].setToolTip(color)
