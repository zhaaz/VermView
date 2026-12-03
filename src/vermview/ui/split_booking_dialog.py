from __future__ import annotations

from datetime import timedelta

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from vermview.models import Apartment, Booking
from vermview.ui.date_input import DateInput


class SplitBookingDialog(QDialog):
    def __init__(
        self,
        booking: Booking,
        apartments: list[Apartment],
        suggested_date: QDate | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.booking = booking
        self.setWindowTitle("Vorgang teilen")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(
                f"{booking.booking_number} wird in zwei verknüpfte Teilvorgänge aufgeteilt."
            )
        )
        form = QFormLayout()
        default_date = booking.arrival_date + timedelta(
            days=max(1, (booking.departure_date - booking.arrival_date).days // 2)
        )
        self.split_date = DateInput(suggested_date or QDate(*default_date.timetuple()[:3]))
        self.apartment = QComboBox()
        for apartment in apartments:
            self.apartment.addItem(f"{apartment.code} – {apartment.name}", apartment.id)
        form.addRow("Wechsel am*", self.split_date)
        form.addRow("Zweites Apartment*", self.apartment)
        layout.addLayout(form)
        layout.addWidget(
            QLabel(
                "Der Gesamtpreis wird anteilig nach Übernachtungen auf beide Teile verteilt."
            )
        )
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Teilen")
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept_if_valid(self) -> None:
        split_date = self.split_date.date().toPython()
        if not self.booking.arrival_date < split_date < self.booking.departure_date:
            QMessageBox.warning(
                self,
                "Datum prüfen",
                "Der Wechsel muss nach der Anreise und vor der Abreise liegen.",
            )
            return
        self.accept()
