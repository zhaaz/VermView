from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from vermview.ui.application_settings import (
    ApplicationPreferences,
    load_application_preferences,
    save_application_preferences,
)
from vermview.ui.styles import APP_STYLESHEET, DARK_STYLESHEET


class SettingsPage(QWidget):
    preferences_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._build_ui()
        self.refresh()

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
        self.navigation = QComboBox()
        self.navigation.addItem("Einfach – Woche vor/zurück und Heute", "simple")
        self.navigation.addItem("Erweitert – zusätzlich freie Datumswahl", "extended")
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
        calendar_form.addRow("Navigation", self.navigation)
        calendar_form.addRow("Standardansicht", self.period)
        calendar_form.addRow("", self.show_cancelled)
        layout.addWidget(calendar)

        note = QLabel(
            "Die Einstellungen werden lokal für diesen Benutzer gespeichert und verändern "
            "keine Buchungs- oder Rechnungsdaten.",
            objectName="MutedText",
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        save_button = QPushButton("Einstellungen übernehmen")
        save_button.setProperty("primary", True)
        layout.addWidget(save_button)
        layout.addStretch(1)
        save_button.clicked.connect(self._save)

    def refresh(self) -> None:
        preferences = load_application_preferences()
        self.dark_mode.setChecked(preferences.dark_mode)
        self.navigation.setCurrentIndex(
            max(0, self.navigation.findData(preferences.calendar_navigation))
        )
        self.period.setCurrentIndex(max(0, self.period.findData(preferences.calendar_period_days)))
        self.show_cancelled.setChecked(preferences.show_cancelled)

    def _save(self) -> None:
        preferences = ApplicationPreferences(
            dark_mode=self.dark_mode.isChecked(),
            calendar_navigation=str(self.navigation.currentData()),
            calendar_period_days=int(self.period.currentData()),
            show_cancelled=self.show_cancelled.isChecked(),
        )
        save_application_preferences(preferences)
        application = QApplication.instance()
        if application is not None:
            application.setStyleSheet(
                DARK_STYLESHEET if preferences.dark_mode else APP_STYLESHEET
            )
        self.preferences_changed.emit(preferences)
