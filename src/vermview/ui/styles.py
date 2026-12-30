from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


APP_STYLESHEET = """
QWidget {
    color: #172033;
    font-family: "Segoe UI";
    font-size: 14px;
}
QMainWindow, QWidget#RootWidget, QDialog, QMessageBox, QTabWidget::pane {
    background: #F4F6FA;
}
QFrame#Sidebar {
    background: #172033;
    border: none;
}
QLabel#Brand {
    color: #FFFFFF;
    font-size: 24px;
    font-weight: 700;
    padding: 8px 12px;
}
QLabel#BrandCaption {
    color: #9DAAC2;
    font-size: 12px;
    padding: 0 12px 18px 12px;
}
QPushButton[nav="true"] {
    font-size: 16px;
    background: transparent;
    color: #C7D0E0;
    border: none;
    border-radius: 8px;
    padding: 7px 6px;
    text-align: left;
    font-weight: 500;
}
QPushButton[nav="true"]:hover {
    background: #222E45;
    color: #FFFFFF;
}
QPushButton[nav="true"]:checked {
    background: #4F6BED;
    color: #FFFFFF;
}
QLabel#PageTitle {
    color: #172033;
    font-size: 28px;
    font-weight: 700;
}
QLabel#PageSubtitle {
    color: #6E7890;
    font-size: 14px;
}
QFrame#Card {
    background: #FFFFFF;
    border: 1px solid #E2E7F0;
    border-radius: 12px;
}
QLabel#CardTitle {
    color: #172033;
    font-size: 18px;
    font-weight: 600;
}
QLabel#MutedText {
    color: #6E7890;
}
QLabel#StatusBadge {
    background: #E7F7EF;
    color: #19764A;
    border-radius: 9px;
    padding: 5px 10px;
    font-weight: 600;
}
QLabel#DialogTitle {
    font-size: 22px;
    font-weight: 700;
}
QGroupBox {
    background: #FFFFFF;
    border: 1px solid #E2E7F0;
    border-radius: 10px;
    font-weight: 600;
    margin-top: 10px;
    padding: 14px 10px 10px 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 5px;
}
QLineEdit, QPlainTextEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {
    background: #FFFFFF;
    border: 1px solid #CBD3E1;
    border-radius: 7px;
    padding: 8px 10px;
    selection-background-color: #4F6BED;
}
QLineEdit, QComboBox, QDateEdit, QDateTimeEdit, QSpinBox, QDoubleSpinBox {
    min-height: 18px;
    padding-top: 4px;
    padding-bottom: 4px;
}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #4F6BED;
}
QPushButton {
    background: #FFFFFF;
    border: 1px solid #CBD3E1;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background: #F0F3F9;
}
QPushButton:disabled {
    color: #A3AABB;
    background: #F5F6F8;
}
QPushButton[primary="true"] {
    background: #4F6BED;
    color: #FFFFFF;
    border-color: #4F6BED;
}
QPushButton[primary="true"]:hover {
    background: #4058CF;
}
QTableWidget {
    background: #FFFFFF;
    alternate-background-color: #F8F9FC;
    border: 1px solid #E2E7F0;
    border-radius: 9px;
    gridline-color: #E8ECF3;
    selection-background-color: #E8EDFF;
    selection-color: #172033;
}
QHeaderView::section {
    background: #EEF1F6;
    color: #4A556D;
    border: none;
    border-bottom: 1px solid #DDE2EB;
    padding: 9px;
    font-weight: 600;
}
"""

_BASE = APP_STYLESHEET
APP_STYLESHEET += """
QScrollArea, QScrollArea > QWidget > QWidget, QStackedWidget {
    background: #F4F6FA;
}
QTabBar::tab {
    background: #E2E7F0;
    padding: 8px 14px;
    border: 1px solid #CBD3E1;
}
QTabBar::tab:selected { background: white; }
QListView, QComboBox QAbstractItemView, QMenu, QCalendarWidget QAbstractItemView {
    background: white;
    color: #172033;
    alternate-background-color: #EEF1F6;
    selection-background-color: #2854C5;
    selection-color: white;
}
QListView::item:selected, QComboBox QAbstractItemView::item:selected,
QMenu::item:selected {
    background: #2854C5;
    color: white;
}
QCalendarWidget QWidget#qt_calendar_navigationbar,
QCalendarWidget QToolButton {
    background: #EEF1F6;
    color: #172033;
}
QCalendarWidget QToolButton:hover { background: #DCE5FF; }
"""

DARK_STYLESHEET = _BASE + """
QMainWindow, QWidget#RootWidget, QDialog, QStackedWidget, QTabWidget::pane {
    background: #0F172A;
    color: #E2E8F0;
}
QLabel, QGroupBox, QCheckBox, QRadioButton {
    color: #E2E8F0;
}
QLabel#PageTitle, QLabel#DialogTitle, QLabel#CardTitle {
    color: #F8FAFC;
}
QLabel#PageSubtitle, QLabel#MutedText {
    color: #94A3B8;
}
QFrame#Card {
    background: #172033;
    border-color: #334155;
}
QGroupBox {
    background: #172033;
    color: #E2E8F0;
    border-color: #334155;
}
QGroupBox::title {
    color: #CBD5E1;
    background: #0F172A;
}
QTabWidget::pane {
    border: 1px solid #334155;
}
QTabBar::tab {
    background: #172033;
    color: #CBD5E1;
    border: 1px solid #334155;
    padding: 8px 14px;
}
QTabBar::tab:selected {
    background: #334155;
    color: #FFFFFF;
}
QTabBar::tab:hover {
    background: #263449;
}
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox,
QDateEdit, QTableWidget, QListWidget {
    background: #1E293B;
    color: #E2E8F0;
    border-color: #475569;
    selection-background-color: #4F6BED;
    selection-color: #FFFFFF;
}
QComboBox QAbstractItemView {
    background: #1E293B;
    color: #E2E8F0;
    border: 1px solid #475569;
    outline: 0;
    selection-background-color: #4F6BED;
    selection-color: #FFFFFF;
}
QComboBox QAbstractItemView::item {
    min-height: 28px;
    padding: 4px 8px;
}
QComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected {
    background: #4F6BED;
    color: #FFFFFF;
}
QTableWidget {
    alternate-background-color: #172033;
    gridline-color: #334155;
}
QHeaderView::section {
    background: #1E293B;
    color: #CBD5E1;
    border-color: #475569;
}
QPushButton {
    background: #1E293B;
    color: #E2E8F0;
    border-color: #475569;
}
QPushButton:hover { background: #334155; }
QPushButton:disabled {
    background: #172033;
    color: #64748B;
    border-color: #334155;
}
QPushButton[primary="true"] {
    background: #4F6BED;
    color: #FFFFFF;
    border-color: #6278E8;
}
QPushButton[primary="true"]:hover { background: #4058CF; }
QMenu { background: #1E293B; color: #E2E8F0; }
QMenu::item:selected { background: #334155; }
QToolTip {
    background: #1E293B;
    color: #F8FAFC;
    border: 1px solid #64748B;
}
QScrollArea, QScrollArea > QWidget > QWidget {
    background: #0F172A;
}
"""



def apply_theme(application: QApplication, dark: bool) -> None:
    # Fusion can inherit a macOS palette opposite to the saved VermView theme.
    palette = application.style().standardPalette()
    role = QPalette.ColorRole
    window, base, alternate, text, muted = (
        ("#0F172A", "#1E293B", "#172033", "#E2E8F0", "#94A3B8")
        if dark else ("#F4F6FA", "#FFFFFF", "#EEF1F6", "#172033", "#56647A")
    )
    for key, value in {
        role.Window: window, role.Base: base, role.AlternateBase: alternate,
        role.Button: base, role.WindowText: text, role.ButtonText: text,
        role.Text: text, role.PlaceholderText: muted, role.Highlight: "#2854C5",
        role.HighlightedText: "#FFFFFF", role.ToolTipBase: base, role.ToolTipText: text,
    }.items():
        palette.setColor(key, QColor(value))
    for key in (role.Text, role.ButtonText, role.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, key, QColor(muted))
    application.setPalette(palette)
    application.setStyleSheet(DARK_STYLESHEET if dark else APP_STYLESHEET)
