from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment
from vermview.services.booking_service import BookingData
from vermview.services.customer_service import CustomerService
from vermview.ui.customer_dialog import CustomerDialog


class QuickReservationDialog(QDialog):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        apartment: Apartment,
        arrival_date: date,
        departure_date: date,
        guest_count: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.customer_service = CustomerService(session_factory)
        self.apartment = apartment
        self.arrival_date = arrival_date
        self.departure_date = departure_date
        self.guest_count = guest_count
        self.setWindowTitle("Reservierung starten")
        self.setMinimumWidth(540)
        self._build_ui()
        self._load_customers()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)
        layout.addWidget(QLabel("Reservierung starten", objectName="DialogTitle"))
        layout.addWidget(
            QLabel(
                f"{self.apartment.code} – {self.apartment.name}\n"
                f"{self.arrival_date:%d.%m.%Y} bis {self.departure_date:%d.%m.%Y} · "
                f"{self.guest_count} Gäste"
            )
        )
        layout.addWidget(
            QLabel(
                "Der Anrufer ist noch nicht erfasst? Lege ihn hier direkt an; "
                "er wird automatisch für diese Reservierung ausgewählt.",
                objectName="MutedText",
            )
        )

        form = QFormLayout()
        customer_row = QHBoxLayout()
        self.customer = QComboBox()
        self.customer.setMinimumWidth(300)
        self.new_customer = QPushButton("+ Neuen Kunden direkt anlegen")
        self.new_customer.setProperty("primary", True)
        customer_row.addWidget(self.customer, 1)
        customer_row.addWidget(self.new_customer)
        self.total_gross = QDoubleSpinBox()
        self.total_gross.setDecimals(2)
        self.total_gross.setRange(0, 999_999_999.99)
        self.total_gross.setSuffix(" €")
        self.total_gross.setSingleStep(10)
        form.addRow("Kunde*", customer_row)
        form.addRow("Vereinbarter Preis*", self.total_gross)
        layout.addLayout(form)

        hint = QLabel(
            "Weitere Angaben können später am Vorgang ergänzt werden.",
            objectName="MutedText",
        )
        self.customer_status = QLabel(objectName="MutedText")
        layout.addWidget(hint)
        layout.addWidget(self.customer_status)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Reservierung speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        layout.addWidget(buttons)
        self.new_customer.clicked.connect(self._create_customer)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)

    def _load_customers(self, selected_id: int | None = None) -> None:
        self.customer.clear()
        for item in self.customer_service.list_customers():
            self.customer.addItem(f"{item.customer_number} – {item.display_name}", item.id)
        if selected_id is not None:
            self.customer.setCurrentIndex(self.customer.findData(selected_id))

    def _create_customer(self) -> None:
        dialog = CustomerDialog(parent=self)
        if dialog.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                customer = self.customer_service.create_customer(dialog.customer_data())
                self._load_customers(customer.id)
                self.customer_status.setText(
                    f"{customer.customer_number} – {customer.display_name} wurde übernommen."
                )
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _validate_and_accept(self) -> None:
        if self.customer.currentData() is None:
            QMessageBox.warning(
                self, "Kunde fehlt", "Bitte einen Kunden auswählen oder neu anlegen."
            )
            return
        self.accept()

    def booking_data(self) -> BookingData:
        return BookingData(
            apartment_id=self.apartment.id,
            customer_id=self.customer.currentData(),
            status="reserved",
            arrival_date=self.arrival_date,
            departure_date=self.departure_date,
            total_gross=Decimal(str(self.total_gross.value())).quantize(Decimal("0.01")),
            guest_name=None,
            guest_count=self.guest_count,
            notes=None,
        )
