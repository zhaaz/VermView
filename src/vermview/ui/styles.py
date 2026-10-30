APP_STYLESHEET = """
QWidget {
    color: #172033;
    font-family: "Segoe UI";
    font-size: 14px;
}
QMainWindow, QWidget#RootWidget {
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
    background: transparent;
    color: #C7D0E0;
    border: none;
    border-radius: 8px;
    padding: 11px 14px;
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

