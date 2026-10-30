from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from vermview.models import Customer
from vermview.services.customer_service import CustomerData


class CustomerDialog(QDialog):
    def __init__(self, customer: Customer | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.customer = customer
        self.setWindowTitle("Kunde bearbeiten" if customer else "Kunde anlegen")
        self.setMinimumWidth(650)
        self._build_ui()
        if customer is not None:
            self._load_customer(customer)
        self._update_type_fields()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        title = QLabel(self.windowTitle())
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        identity = QGroupBox("Person oder Firma")
        identity_form = QFormLayout(identity)
        self.customer_type = QComboBox()
        self.customer_type.addItem("Privatperson", "private")
        self.customer_type.addItem("Firma", "company")
        self.company_name = QLineEdit()
        self.first_name = QLineEdit()
        self.last_name = QLineEdit()
        self.contact_person = QLineEdit()
        identity_form.addRow("Typ*", self.customer_type)
        identity_form.addRow("Firma", self.company_name)
        identity_form.addRow("Vorname", self.first_name)
        identity_form.addRow("Nachname", self.last_name)
        identity_form.addRow("Ansprechpartner", self.contact_person)
        layout.addWidget(identity)

        contact = QGroupBox("Kontakt")
        contact_form = QFormLayout(contact)
        self.email = QLineEdit()
        self.phone = QLineEdit()
        self.mobile = QLineEdit()
        contact_form.addRow("E-Mail", self.email)
        contact_form.addRow("Telefon", self.phone)
        contact_form.addRow("Mobil", self.mobile)
        layout.addWidget(contact)

        address = QGroupBox("Rechnungsanschrift")
        address_form = QFormLayout(address)
        self.street = QLineEdit()
        self.house_number = QLineEdit()
        street_row = QHBoxLayout()
        street_row.addWidget(self.street, 1)
        street_row.addWidget(self.house_number)
        self.address_extra = QLineEdit()
        self.postal_code = QLineEdit()
        self.city = QLineEdit()
        city_row = QHBoxLayout()
        city_row.addWidget(self.postal_code)
        city_row.addWidget(self.city, 1)
        self.country = QLineEdit("Deutschland")
        address_form.addRow("Straße / Hausnr.", street_row)
        address_form.addRow("Zusatz", self.address_extra)
        address_form.addRow("PLZ / Ort", city_row)
        address_form.addRow("Land", self.country)
        layout.addWidget(address)

        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Interne Notizen")
        self.notes.setMaximumHeight(90)
        layout.addWidget(self.notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.customer_type.currentIndexChanged.connect(self._update_type_fields)

    def _update_type_fields(self) -> None:
        is_company = self.customer_type.currentData() == "company"
        self.company_name.setEnabled(is_company)
        self.contact_person.setEnabled(is_company)
        self.first_name.setEnabled(not is_company)
        self.last_name.setEnabled(not is_company)

    def _load_customer(self, customer: Customer) -> None:
        index = self.customer_type.findData(customer.customer_type)
        self.customer_type.setCurrentIndex(max(index, 0))
        for field in (
            "company_name",
            "first_name",
            "last_name",
            "contact_person",
            "email",
            "phone",
            "mobile",
            "street",
            "house_number",
            "address_extra",
            "postal_code",
            "city",
            "country",
        ):
            getattr(self, field).setText(getattr(customer, field) or "")
        self.notes.setPlainText(customer.notes or "")

    def _validate_and_accept(self) -> None:
        if self.customer_type.currentData() == "company":
            if not self.company_name.text().strip():
                self._validation_error("Bitte einen Firmennamen eingeben.", self.company_name)
                return
        elif not self.last_name.text().strip():
            self._validation_error("Bitte einen Nachnamen eingeben.", self.last_name)
            return

        email = self.email.text().strip()
        if email and "@" not in email:
            self._validation_error("Bitte eine gültige E-Mail-Adresse eingeben.", self.email)
            return
        self.accept()

    def _validation_error(self, message: str, field: QWidget) -> None:
        QMessageBox.warning(self, "Eingabe prüfen", message)
        field.setFocus()

    def customer_data(self) -> CustomerData:
        def value(field: QLineEdit) -> str | None:
            text = field.text().strip()
            return text or None

        is_company = self.customer_type.currentData() == "company"
        notes = self.notes.toPlainText().strip()
        return CustomerData(
            customer_type=self.customer_type.currentData(),
            company_name=value(self.company_name) if is_company else None,
            first_name=value(self.first_name) if not is_company else None,
            last_name=value(self.last_name) if not is_company else None,
            contact_person=value(self.contact_person) if is_company else None,
            email=value(self.email),
            phone=value(self.phone),
            mobile=value(self.mobile),
            street=value(self.street),
            house_number=value(self.house_number),
            address_extra=value(self.address_extra),
            postal_code=value(self.postal_code),
            city=value(self.city),
            country=self.country.text().strip() or "Deutschland",
            notes=notes or None,
        )
