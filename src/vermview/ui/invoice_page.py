from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Invoice
from vermview.services.document_integrity import DocumentIntegrityError, verify_document
from vermview.services.invoice_service import InvoiceService
from vermview.ui.document_editor_dialog import DocumentEditorDialog
from vermview.ui.payment_dialog import PaymentDialog


class InvoicePage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session], document_dir: Path) -> None:
        super().__init__()
        self.service = InvoiceService(session_factory, document_dir)
        self._invoices: list[Invoice] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 36)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Rechnungen", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Rechnungen aus Buchungen ausstellen und als PDF öffnen",
                objectName="PageSubtitle",
            )
        )
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechnung, Vorgang, Kunde oder Unterkunft suchen …")
        self.search.setClearButtonEnabled(True)
        toolbar.addWidget(self.search, 1)
        toolbar.addStretch(1)
        self.open_button = QPushButton("PDF öffnen")
        self.open_cancellation_button = QPushButton("Storno-PDF öffnen")
        self.cancel_button = QPushButton("Rechnung stornieren")
        self.payment_button = QPushButton("Zahlung bearbeiten")
        self.create_button = QPushButton("+ Rechnung ausstellen")
        self.create_button.setProperty("primary", True)
        toolbar.addWidget(self.open_button)
        toolbar.addWidget(self.open_cancellation_button)
        toolbar.addWidget(self.cancel_button)
        toolbar.addWidget(self.payment_button)
        toolbar.addWidget(self.create_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            (
                "Rechnung",
                "Dokument",
                "Zahlung",
                "Datum",
                "Vorgang",
                "Leistungszeitraum",
                "Kunde",
                "Unterkunft",
                "Betrag",
            )
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in (0, 1, 2, 3, 4, 5, 8):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (6, 7):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        self.empty_label = QLabel("Noch keine Rechnungen vorhanden.", objectName="MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.create_button.clicked.connect(self._create_invoice)
        self.search.textChanged.connect(self._apply_filter)
        self.cancel_button.clicked.connect(self._cancel_invoice)
        self.payment_button.clicked.connect(self._edit_payment)
        self.open_button.clicked.connect(self._open_pdf)
        self.open_cancellation_button.clicked.connect(self._open_cancellation_pdf)
        self.table.itemDoubleClicked.connect(lambda _item: self._open_pdf())
        self.table.itemSelectionChanged.connect(self._update_actions)
        self._update_actions()

    def refresh(self) -> None:
        self._invoices = self.service.list_invoices()
        self.table.setRowCount(len(self._invoices))
        for row, invoice in enumerate(self._invoices):
            booking = invoice.booking
            values = (
                invoice.invoice_number,
                "Storniert" if invoice.cancellation is not None else "Ausgestellt",
                {
                    "open": "Offen",
                    "partial": "Teilweise bezahlt",
                    "paid": "Bezahlt",
                }.get(invoice.payment_status, invoice.payment_status),
                invoice.issued_at.strftime("%d.%m.%Y"),
                ", ".join(b.booking_number for b in invoice.bookings),
                f"{invoice.service_start:%d.%m.%Y} – {invoice.service_end:%d.%m.%Y}",
                booking.customer.display_name,
                ", ".join(f"{b.apartment.code} – {b.apartment.name}" for b in invoice.bookings),
                f"{invoice.gross_amount:.2f} €".replace(".", ","),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, invoice.id)
                if column == 8:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, item)
        self._apply_filter()
        self._update_actions()

    def _apply_filter(self) -> None:
        needle = self.search.text().strip().casefold()
        visible_rows = 0
        payment_labels = {
            "open": "Offen",
            "partial": "Teilweise bezahlt",
            "paid": "Bezahlt",
        }
        for row, invoice in enumerate(self._invoices):
            booking = invoice.booking
            haystack = " ".join(
                (
                    invoice.invoice_number,
                    payment_labels.get(invoice.payment_status, invoice.payment_status),
                    ", ".join(b.booking_number for b in invoice.bookings),
                    booking.customer.display_name,
                    " ".join(f"{b.apartment.code} {b.apartment.name}" for b in invoice.bookings),
                )
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.empty_label.setVisible(visible_rows == 0)

    def _selected_invoice(self) -> Invoice | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        invoice_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return next((item for item in self._invoices if item.id == invoice_id), None)

    def _update_actions(self) -> None:
        self.open_button.setEnabled(self._selected_invoice() is not None)
        invoice = self._selected_invoice()
        self.cancel_button.setEnabled(
            invoice is not None and invoice.cancellation is None
        )
        self.open_cancellation_button.setEnabled(
            invoice is not None and invoice.cancellation is not None
        )
        self.payment_button.setEnabled(
            invoice is not None and invoice.cancellation is None
        )

    def _edit_payment(self) -> None:
        invoice = self._selected_invoice()
        if invoice is None or invoice.cancellation is not None:
            return
        dialog = PaymentDialog(invoice, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        data = dialog.payment_data()
        try:
            self.service.update_payment(
                invoice.id,
                status=data.status,
                paid_at=data.paid_at,
                note=data.note,
            )
        except (LookupError, ValueError) as error:
            QMessageBox.critical(self, "Zahlung konnte nicht gespeichert werden", str(error))
            return
        self.refresh()
        QMessageBox.information(
            self, "Zahlung gespeichert", "Der Zahlungsstatus wurde aktualisiert."
        )

    def _create_invoice(self) -> None:
        bookings = self.service.list_eligible_bookings()
        if not bookings:
            QMessageBox.information(
                self,
                "Keine Buchung verfügbar",
                "Es gibt aktuell keine Buchung ohne bereits ausgestellte Rechnung.",
            )
            return
        labels = [
            f"{item.booking_number} · {item.customer.display_name} · "
            f"{item.arrival_date:%d.%m.%Y} · {item.total_gross:.2f} €".replace(".", ",")
            for item in bookings
        ]
        selected, accepted = QInputDialog.getItem(
            self, "Rechnung ausstellen", "Buchung auswählen:", labels, 0, False
        )
        if not accepted:
            return
        booking = bookings[labels.index(selected)]
        dialog = DocumentEditorDialog(
            kind="Rechnung",
            booking_id=booking.id,
            service=self.service,
            preview_dir=self.service.preview_dir,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            invoice = dialog.created_document
            self.refresh()
            QMessageBox.information(
                self,
                "Rechnung erstellt",
                f"Die Rechnung {invoice.invoice_number} wurde als PDF gespeichert.",
            )

    def _cancel_invoice(self) -> None:
        invoice = self._selected_invoice()
        if invoice is None or invoice.cancellation is not None:
            return
        reason, accepted = QInputDialog.getText(
            self, "Rechnung stornieren", "Stornierungsgrund (optional):"
        )
        if not accepted:
            return
        if (
            QMessageBox.warning(
                self,
                "Stornorechnung verbindlich erstellen",
                f"Für {invoice.invoice_number} wird eine unveränderliche Stornorechnung "
                "erstellt. Fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            cancellation = self.service.cancel_invoice(invoice.id, reason=reason)
            self.refresh()
            QMessageBox.information(
                self,
                "Rechnung storniert",
                f"Die Stornorechnung {cancellation.cancellation_number} wurde gespeichert.",
            )
        except Exception as error:
            QMessageBox.critical(self, "Stornierung fehlgeschlagen", str(error))

    def _open_pdf(self) -> None:
        invoice = self._selected_invoice()
        if invoice is None:
            return
        path = Path(invoice.pdf_path)
        try:
            verify_document(path, invoice.document_hash)
        except DocumentIntegrityError as error:
            QMessageBox.warning(self, "PDF-Integrität nicht bestätigt", str(error))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _open_cancellation_pdf(self) -> None:
        invoice = self._selected_invoice()
        if invoice is None or invoice.cancellation is None:
            return
        path = Path(invoice.cancellation.pdf_path)
        try:
            verify_document(path, invoice.cancellation.document_hash)
        except DocumentIntegrityError as error:
            QMessageBox.warning(self, "PDF-Integrität nicht bestätigt", str(error))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
