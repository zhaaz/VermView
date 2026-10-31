from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Invoice
from vermview.services.invoice_service import InvoiceService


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
        toolbar.addStretch(1)
        self.open_button = QPushButton("PDF öffnen")
        self.create_button = QPushButton("+ Rechnung ausstellen")
        self.create_button.setProperty("primary", True)
        toolbar.addWidget(self.open_button)
        toolbar.addWidget(self.create_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ("Rechnung", "Datum", "Vorgang", "Leistungszeitraum", "Kunde", "Unterkunft", "Betrag")
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in (0, 1, 2, 3, 6):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (4, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        self.empty_label = QLabel("Noch keine Rechnungen vorhanden.", objectName="MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.create_button.clicked.connect(self._create_invoice)
        self.open_button.clicked.connect(self._open_pdf)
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
                invoice.issued_at.strftime("%d.%m.%Y"),
                booking.booking_number,
                f"{invoice.service_start:%d.%m.%Y} – {invoice.service_end:%d.%m.%Y}",
                booking.customer.display_name,
                f"{booking.apartment.code} – {booking.apartment.name}",
                f"{invoice.gross_amount:.2f} €".replace(".", ","),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, invoice.id)
                if column == 6:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, item)
        self.empty_label.setVisible(not self._invoices)
        self._update_actions()

    def _selected_invoice(self) -> Invoice | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        invoice_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return next((item for item in self._invoices if item.id == invoice_id), None)

    def _update_actions(self) -> None:
        self.open_button.setEnabled(self._selected_invoice() is not None)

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
        tax_label, tax_accepted = QInputDialog.getItem(
            self,
            "Steuersatz auswählen",
            "Umsatzsteuersatz für diese Rechnung:",
            ("0 %", "7 %", "19 %"),
            1,
            False,
        )
        if not tax_accepted:
            return
        tax_rate = Decimal(tax_label.removesuffix(" %"))
        if (
            QMessageBox.question(
                self,
                "Rechnung verbindlich ausstellen",
                f"Für {booking.booking_number} wird eine fortlaufend nummerierte Rechnung "
                "erstellt. Der Vorgang ist danach gegen Änderungen geschützt. Fortfahren?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            invoice = self.service.create_invoice(booking.id, tax_rate=tax_rate)
            self.refresh()
            QMessageBox.information(
                self,
                "Rechnung erstellt",
                f"Die Rechnung {invoice.invoice_number} wurde als PDF gespeichert.",
            )
        except Exception as error:
            QMessageBox.critical(self, "Rechnung fehlgeschlagen", str(error))

    def _open_pdf(self) -> None:
        invoice = self._selected_invoice()
        if invoice is None:
            return
        path = Path(invoice.pdf_path)
        if not path.exists():
            QMessageBox.warning(
                self, "PDF fehlt", "Die gespeicherte PDF-Datei wurde nicht gefunden."
            )
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
