from __future__ import annotations

from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import BusinessProfile
from vermview.services.business_profile_service import (
    BusinessProfileData,
    BusinessProfileService,
)
from vermview.services.undo_service import CallbackCommand, UndoManager, data_from_model


class BusinessProfilePage(QWidget):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        undo_manager: UndoManager | None = None,
    ) -> None:
        super().__init__()
        self.service = BusinessProfileService(session_factory)
        self.undo_manager = undo_manager or UndoManager(self)
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(12)
        title_row = QHBoxLayout()
        title_column = QVBoxLayout()
        title_column.addWidget(QLabel("Stammdaten", objectName="PageTitle"))
        title_column.addWidget(
            QLabel(
                "Eigene Angaben für Angebote, Rechnungen und Geschäftskorrespondenz",
                objectName="PageSubtitle",
            )
        )
        title_row.addLayout(title_column, 1)
        self.save_button = QPushButton("Stammdaten speichern")
        self.save_button.setProperty("primary", True)
        title_row.addWidget(self.save_button)
        layout.addLayout(title_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 12, 0)
        content_layout.setSpacing(12)

        first_row = QHBoxLayout()
        first_row.addWidget(self._identity_group(), 1)
        first_row.addWidget(self._address_group(), 1)
        content_layout.addLayout(first_row)

        second_row = QHBoxLayout()
        second_row.addWidget(self._tax_group(), 1)
        second_row.addWidget(self._bank_group(), 1)
        content_layout.addLayout(second_row)

        footer_group = QGroupBox("Zusatz für Dokumente")
        footer_layout = QVBoxLayout(footer_group)
        self.invoice_footer = QPlainTextEdit()
        self.invoice_footer.setPlaceholderText("Optionaler Hinweis unter Angeboten und Rechnungen")
        self.invoice_footer.setMaximumHeight(100)
        footer_layout.addWidget(self.invoice_footer)
        content_layout.addWidget(footer_group)
        content_layout.addStretch(1)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        self.status_label = QLabel(objectName="MutedText")
        layout.addWidget(self.status_label)
        self.save_button.clicked.connect(self._save)

    def _identity_group(self) -> QGroupBox:
        group = QGroupBox("Absender und Kontakt")
        form = QFormLayout(group)
        self.company_name = QLineEdit()
        self.first_name = QLineEdit()
        self.last_name = QLineEdit()
        self.contact_person = QLineEdit()
        self.email = QLineEdit()
        self.phone = QLineEdit()
        self.website = QLineEdit()
        form.addRow("Firma", self.company_name)
        form.addRow("Vorname", self.first_name)
        form.addRow("Nachname", self.last_name)
        form.addRow("Ansprechpartner", self.contact_person)
        form.addRow("E-Mail", self.email)
        form.addRow("Telefon", self.phone)
        form.addRow("Internetseite", self.website)
        return group

    def _address_group(self) -> QGroupBox:
        group = QGroupBox("Anschrift")
        form = QFormLayout(group)
        self.street = QLineEdit()
        self.house_number = QLineEdit()
        self.address_extra = QLineEdit()
        self.postal_code = QLineEdit()
        self.city = QLineEdit()
        self.country = QLineEdit("Deutschland")
        form.addRow("Straße", self.street)
        form.addRow("Hausnummer", self.house_number)
        form.addRow("Zusatz", self.address_extra)
        form.addRow("Postleitzahl", self.postal_code)
        form.addRow("Ort", self.city)
        form.addRow("Land", self.country)
        return group

    def _tax_group(self) -> QGroupBox:
        group = QGroupBox("Steuerangaben")
        form = QFormLayout(group)
        self.tax_number = QLineEdit()
        self.vat_id = QLineEdit()
        form.addRow("Steuernummer", self.tax_number)
        form.addRow("USt-IdNr.", self.vat_id)
        return group

    def _bank_group(self) -> QGroupBox:
        group = QGroupBox("Bankverbindung")
        form = QFormLayout(group)
        self.bank_name = QLineEdit()
        self.iban = QLineEdit()
        self.bic = QLineEdit()
        form.addRow("Bank", self.bank_name)
        form.addRow("IBAN", self.iban)
        form.addRow("BIC", self.bic)
        return group

    def refresh(self) -> None:
        profile = self.service.get_profile()
        if profile is None:
            self.status_label.setText("Noch keine eigenen Stammdaten gespeichert.")
            return
        self._load(profile)
        self.status_label.setText("Gespeicherte Stammdaten geladen.")

    def _load(self, profile: BusinessProfile) -> None:
        for field in (
            "company_name",
            "first_name",
            "last_name",
            "contact_person",
            "street",
            "house_number",
            "address_extra",
            "postal_code",
            "city",
            "country",
            "email",
            "phone",
            "website",
            "tax_number",
            "vat_id",
            "bank_name",
            "iban",
            "bic",
        ):
            getattr(self, field).setText(getattr(profile, field) or "")
        self.invoice_footer.setPlainText(profile.invoice_footer or "")

    @staticmethod
    def _text(field: QLineEdit) -> str | None:
        return field.text().strip() or None

    def profile_data(self) -> BusinessProfileData:
        return BusinessProfileData(
            company_name=self._text(self.company_name),
            first_name=self._text(self.first_name),
            last_name=self._text(self.last_name),
            contact_person=self._text(self.contact_person),
            street=self._text(self.street),
            house_number=self._text(self.house_number),
            address_extra=self._text(self.address_extra),
            postal_code=self._text(self.postal_code),
            city=self._text(self.city),
            country=self.country.text().strip() or "Deutschland",
            email=self._text(self.email),
            phone=self._text(self.phone),
            website=self._text(self.website),
            tax_number=self._text(self.tax_number),
            vat_id=self._text(self.vat_id),
            bank_name=self._text(self.bank_name),
            iban=self._text(self.iban),
            bic=self._text(self.bic),
            invoice_footer=self.invoice_footer.toPlainText().strip() or None,
        )

    def _save(self) -> None:
        try:
            profile = self.service.get_profile()
            before = (
                data_from_model(BusinessProfileData, profile) if profile is not None else None
            )
            after = self.profile_data()
            self.service.save_profile(after)
            if before is not None:
                self.undo_manager.push_applied(
                    CallbackCommand(
                        "Eigene Stammdaten geändert",
                        lambda: self.service.save_profile(before),
                        lambda: self.service.save_profile(after),
                    )
                )
            self.status_label.setText("Stammdaten wurden gespeichert.")
        except Exception as error:
            QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))
