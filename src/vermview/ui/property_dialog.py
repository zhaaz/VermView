from __future__ import annotations

from PySide6.QtWidgets import (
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

from vermview.models import Property
from vermview.services.property_apartment_service import PropertyData


class PropertyDialog(QDialog):
    def __init__(
        self, property_item: Property | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.property_item = property_item
        self.setWindowTitle("Objekt bearbeiten" if property_item else "Objekt anlegen")
        self.setMinimumWidth(650)
        self._build_ui()
        if property_item is not None:
            self._load_property(property_item)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)
        layout.addWidget(QLabel(self.windowTitle(), objectName="DialogTitle"))

        identity = QGroupBox("Bezeichnung")
        identity_form = QFormLayout(identity)
        self.code = QLineEdit()
        self.code.setPlaceholderText("z. B. HAUS-NORD")
        self.name = QLineEdit()
        identity_form.addRow("Code*", self.code)
        identity_form.addRow("Name*", self.name)
        layout.addWidget(identity)

        address = QGroupBox("Anschrift")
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
        address_form.addRow("Straße / Hausnr.*", street_row)
        address_form.addRow("Zusatz", self.address_extra)
        address_form.addRow("PLZ / Ort*", city_row)
        address_form.addRow("Land*", self.country)
        layout.addWidget(address)

        self.guest_information = QPlainTextEdit()
        self.guest_information.setPlaceholderText(
            "Objektbezogene Informationen für Gäste und spätere Dokumente"
        )
        self.guest_information.setMaximumHeight(90)
        layout.addWidget(self.guest_information)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Interne Notizen")
        self.notes.setMaximumHeight(80)
        layout.addWidget(self.notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_property(self, property_item: Property) -> None:
        for field in (
            "code",
            "name",
            "street",
            "house_number",
            "address_extra",
            "postal_code",
            "city",
            "country",
        ):
            getattr(self, field).setText(getattr(property_item, field) or "")
        self.guest_information.setPlainText(property_item.guest_information or "")
        self.notes.setPlainText(property_item.notes or "")

    def _validate_and_accept(self) -> None:
        required = (
            (self.code, "Bitte einen eindeutigen Objekt-Code eingeben."),
            (self.name, "Bitte einen Objektnamen eingeben."),
            (self.street, "Bitte die Straße eingeben."),
            (self.house_number, "Bitte die Hausnummer eingeben."),
            (self.postal_code, "Bitte die Postleitzahl eingeben."),
            (self.city, "Bitte den Ort eingeben."),
            (self.country, "Bitte das Land eingeben."),
        )
        for field, message in required:
            if not field.text().strip():
                QMessageBox.warning(self, "Eingabe prüfen", message)
                field.setFocus()
                return
        self.accept()

    def property_data(self) -> PropertyData:
        def value(field: QLineEdit) -> str | None:
            return field.text().strip() or None

        return PropertyData(
            code=self.code.text().strip(),
            name=self.name.text().strip(),
            street=self.street.text().strip(),
            house_number=self.house_number.text().strip(),
            address_extra=value(self.address_extra),
            postal_code=self.postal_code.text().strip(),
            city=self.city.text().strip(),
            country=self.country.text().strip(),
            guest_information=self.guest_information.toPlainText().strip() or None,
            notes=self.notes.toPlainText().strip() or None,
        )
