from PySide6.QtCore import QSettings
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication

from vermview.ui.application_settings import load_application_preferences
from vermview.ui.settings_page import SettingsPage


def test_settings_page_persists_preferences_and_emits_change(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("VermView")
    app.setOrganizationName("VermViewTest")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path))
    QSettings().clear()
    page = SettingsPage()
    spy = QSignalSpy(page.preferences_changed)

    page.dark_mode.setChecked(True)
    page.navigation.setCurrentIndex(page.navigation.findData("simple"))
    page.period.setCurrentIndex(page.period.findData(42))
    page.show_cancelled.setChecked(True)
    page._save()

    preferences = load_application_preferences()
    assert preferences.dark_mode is True
    assert preferences.calendar_navigation == "simple"
    assert preferences.calendar_period_days == 42
    assert preferences.show_cancelled is True
    assert spy.count() == 1
