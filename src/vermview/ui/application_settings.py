from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

BOOKING_COLORS = {
    "offer": ("Anfrage", "#F97316"),
    "booked": ("Buchung", "#2563EB"),
    "booking_com": ("Booking.com", "#EC4899"),
    "completed": ("Ausgecheckt", "#94A3B8"),
    "cancelled": ("Storniert", "#FACC15"),
}


def load_booking_colors() -> dict[str, str]:
    settings = QSettings()
    colors = {}
    for key, (_, default) in BOOKING_COLORS.items():
        color = QColor(str(settings.value(f"calendar/colors/{key}", default)))
        colors[key] = color.name() if color.isValid() else default
    return colors


def save_booking_colors(colors: dict[str, str]) -> None:
    settings = QSettings()
    for key, color in colors.items():
        settings.setValue(f"calendar/colors/{key}", color)


@dataclass(frozen=True, slots=True)
class ApplicationPreferences:
    dark_mode: bool = False
    calendar_period_days: int = 365
    show_cancelled: bool = False


def load_application_preferences() -> ApplicationPreferences:
    defaults = ApplicationPreferences()
    if QApplication.applicationName() != "VermView":
        return defaults
    settings = QSettings()
    return ApplicationPreferences(
        dark_mode=settings.value("appearance/dark_mode", defaults.dark_mode, type=bool),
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
    settings.setValue("calendar/period_days", preferences.calendar_period_days)
    settings.setValue("calendar/show_cancelled", preferences.show_cancelled)
    settings.sync()
