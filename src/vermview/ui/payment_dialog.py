from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QTextEdit,
    QVBoxLayout,
)

from vermview.models import Invoice


@dataclass(frozen=True, slots=True)
class PaymentData:
    status: str
    paid_at: date | None
    note: str | None


class PaymentDialog(QDialog):
    def __init__(self, invoice: Invoice, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setWindowTitle(f"Zahlung · {invoice.invoice_number}")
        self.setMinimumWidth(470)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Rechnungsbetrag: {invoice.gross_amount:.2f} €"))

        form = QFormLayout()
        self.status = QComboBox()
        self.status.addItem("Offen", "open")
        self.status.addItem("Teilweise bezahlt", "partial")
        self.status.addItem("Bezahlt", "paid")
        self.status.setCurrentIndex(max(0, self.status.findData(invoice.payment_status)))
        form.addRow("Zahlungsstatus", self.status)

        self.has_date = QCheckBox("Zahlungsdatum erfassen")
        self.has_date.setChecked(invoice.paid_at is not None)
        form.addRow("", self.has_date)
        self.paid_at = QDateEdit(calendarPopup=True)
        self.paid_at.setDisplayFormat("dd.MM.yyyy")
        value = invoice.paid_at or date.today()
        self.paid_at.setDate(QDate(value.year, value.month, value.day))
        self.paid_at.setEnabled(self.has_date.isChecked())
        self.has_date.toggled.connect(self.paid_at.setEnabled)
        form.addRow("Zahlungsdatum", self.paid_at)

        self.note = QTextEdit()
        self.note.setPlaceholderText("Interne Notiz, nicht Bestandteil der Rechnung")
        self.note.setPlainText(invoice.payment_note or "")
        self.note.setMaximumHeight(100)
        form.addRow("Interne Notiz", self.note)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def payment_data(self) -> PaymentData:
        note = self.note.toPlainText().strip()
        return PaymentData(
            status=str(self.status.currentData()),
            paid_at=self.paid_at.date().toPython() if self.has_date.isChecked() else None,
            note=note or None,
        )
