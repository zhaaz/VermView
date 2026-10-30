from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Owner, Property
from vermview.services.owner_service import OwnerService
from vermview.services.property_apartment_service import (
    ApartmentData,
    PropertyService,
)
from vermview.ui.owner_dialog import OwnerDialog
from vermview.ui.property_dialog import PropertyDialog


class ApartmentDialog(QDialog):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        owners: list[Owner],
        properties: list[Property],
        apartment: Apartment | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.owner_service = OwnerService(session_factory)
        self.property_service = PropertyService(session_factory)
        self.apartment = apartment
        self.setWindowTitle("Unterkunft bearbeiten" if apartment else "Unterkunft anlegen")
        self.setMinimumWidth(650)
        self._build_ui(owners, properties)
        if apartment is not None:
            self._load_apartment(apartment)

    def _build_ui(self, owners: list[Owner], properties: list[Property]) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)
        layout.addWidget(QLabel(self.windowTitle(), objectName="DialogTitle"))

        assignment = QGroupBox("Grunddaten und optionale Zuordnung")
        assignment_form = QFormLayout(assignment)
        self.code = QLineEdit()
        self.code.setPlaceholderText("z. B. A-01")
        self.name = QLineEdit()
        self.property_combo = QComboBox()
        self.property_combo.addItem("Keine Zuordnung", None)
        for property_item in properties:
            self.property_combo.addItem(
                f"{property_item.name} ({property_item.code})", property_item.id
            )
        self.owner_combo = QComboBox()
        self.owner_combo.addItem("Keine Zuordnung", None)
        for owner in owners:
            self.owner_combo.addItem(f"{owner.display_name} ({owner.owner_number})", owner.id)
        property_row = QHBoxLayout()
        property_row.addWidget(self.property_combo, 1)
        self.new_property_button = QPushButton("+ Neu")
        property_row.addWidget(self.new_property_button)
        owner_row = QHBoxLayout()
        owner_row.addWidget(self.owner_combo, 1)
        self.new_owner_button = QPushButton("+ Neu")
        owner_row.addWidget(self.new_owner_button)
        assignment_form.addRow("Code*", self.code)
        assignment_form.addRow("Name*", self.name)
        assignment_form.addRow("Objekt", property_row)
        assignment_form.addRow("Eigentümer", owner_row)
        layout.addWidget(assignment)

        details = QGroupBox("Unterkunftsdaten")
        details_form = QFormLayout(details)
        self.size_sqm = QDoubleSpinBox()
        self.size_sqm.setRange(0, 10000)
        self.size_sqm.setDecimals(2)
        self.size_sqm.setSpecialValueText("Nicht angegeben")
        self.max_guests = QSpinBox()
        self.max_guests.setRange(1, 100)
        self.max_guests.setValue(1)
        self.color = QLineEdit("#4F6BED")
        self.color.setMaxLength(7)
        color_button = QPushButton("Farbe auswählen")
        color_button.clicked.connect(self._choose_color)
        self.new_property_button.clicked.connect(self._create_property)
        self.new_owner_button.clicked.connect(self._create_owner)
        details_form.addRow("Größe in m²", self.size_sqm)
        details_form.addRow("Maximale Gäste*", self.max_guests)
        details_form.addRow("Kalenderfarbe", self.color)
        details_form.addRow("", color_button)
        layout.addWidget(details)

        self.description = QPlainTextEdit()
        self.description.setPlaceholderText("Beschreibung")
        self.description.setMaximumHeight(70)
        layout.addWidget(self.description)
        self.equipment = QPlainTextEdit()
        self.equipment.setPlaceholderText("Ausstattung")
        self.equipment.setMaximumHeight(70)
        layout.addWidget(self.equipment)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Interne Notizen")
        self.notes.setMaximumHeight(70)
        layout.addWidget(self.notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_apartment(self, apartment: Apartment) -> None:
        self.code.setText(apartment.code)
        self.name.setText(apartment.name)
        self.color.setText(apartment.color)
        self.size_sqm.setValue(apartment.size_sqm or 0)
        self.max_guests.setValue(apartment.max_guests)
        self.description.setPlainText(apartment.description or "")
        self.equipment.setPlainText(apartment.equipment or "")
        self.notes.setPlainText(apartment.notes or "")
        property_index = self.property_combo.findData(apartment.property_id)
        owner_index = self.owner_combo.findData(apartment.owner_id)
        self.property_combo.setCurrentIndex(property_index)
        self.owner_combo.setCurrentIndex(owner_index)

    def _choose_color(self) -> None:
        selected = QColorDialog.getColor(QColor(self.color.text()), self, "Kalenderfarbe")
        if selected.isValid():
            self.color.setText(selected.name().upper())

    def _validate_and_accept(self) -> None:
        if not self.code.text().strip():
            self._validation_error("Bitte einen eindeutigen Unterkunfts-Code eingeben.", self.code)
            return
        if not self.name.text().strip():
            self._validation_error("Bitte einen Namen für die Unterkunft eingeben.", self.name)
            return
        if not QColor.isValidColor(self.color.text().strip()):
            self._validation_error("Bitte eine gültige Kalenderfarbe auswählen.", self.color)
            return
        self.accept()

    def _create_owner(self) -> None:
        dialog = OwnerDialog(parent=self)
        if dialog.exec() == OwnerDialog.DialogCode.Accepted:
            try:
                owner = self.owner_service.create_owner(dialog.owner_data())
                self.owner_combo.addItem(f"{owner.display_name} ({owner.owner_number})", owner.id)
                self.owner_combo.setCurrentIndex(self.owner_combo.count() - 1)
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _create_property(self) -> None:
        dialog = PropertyDialog(parent=self)
        if dialog.exec() == PropertyDialog.DialogCode.Accepted:
            try:
                property_item = self.property_service.create_property(dialog.property_data())
                self.property_combo.addItem(
                    f"{property_item.name} ({property_item.code})", property_item.id
                )
                self.property_combo.setCurrentIndex(self.property_combo.count() - 1)
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _validation_error(self, message: str, field: QWidget) -> None:
        QMessageBox.warning(self, "Eingabe prüfen", message)
        field.setFocus()

    def apartment_data(self) -> ApartmentData:
        return ApartmentData(
            code=self.code.text().strip(),
            name=self.name.text().strip(),
            owner_id=self.owner_combo.currentData(),
            property_id=self.property_combo.currentData(),
            color=self.color.text().strip().upper(),
            description=self.description.toPlainText().strip() or None,
            size_sqm=self.size_sqm.value() or None,
            max_guests=self.max_guests.value(),
            equipment=self.equipment.toPlainText().strip() or None,
            notes=self.notes.toPlainText().strip() or None,
        )
