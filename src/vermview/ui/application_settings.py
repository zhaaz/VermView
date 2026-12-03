from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True, slots=True)
class ApplicationPreferences:
    dark_mode: bool = False
    calendar_navigation: str = "extended"
    calendar_period_days: int = 365
    show_cancelled: bool = False


def load_application_preferences() -> ApplicationPreferences:
    defaults = ApplicationPreferences()
    if QApplication.applicationName() != "VermView":
        return defaults
    settings = QSettings()
    return ApplicationPreferences(
        dark_mode=settings.value("appearance/dark_mode", defaults.dark_mode, type=bool),
        calendar_navigation=str(
            settings.value("calendar/navigation", defaults.calendar_navigation)
        ),
        calendar_period_days=int(
            settings.value("calendar/period_days", defaults.calendar_period_days)
        ),
        show_cancelled=settings.value(
            "calendar/show_cancelled", defaults.show_cancelled, type=bool
        ),
    )


def save_application_preferences(preferences: ApplicationPreferences) -> None:
    settings = QSettings()
    settings.setValue("appearance/dark_mode", preferences.dark_mode)
    settings.setValue("calendar/navigation", preferences.calendar_navigation)
    settings.setValue("calendar/period_days", preferences.calendar_period_days)
    settings.setValue("calendar/show_cancelled", preferences.show_cancelled)
    settings.sync()
