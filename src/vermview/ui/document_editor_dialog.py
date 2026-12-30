from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from vermview.services.document_items import DocumentLineItem, totals
from vermview.services.invoice_service import InvoiceService
from vermview.services.offer_service import OfferService


class DocumentEditorDialog(QDialog):
    def __init__(
        self,
        *,
        kind: str,
        booking_id: int | tuple[int, ...],
        service: OfferService | InvoiceService,
        preview_dir: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.kind = kind
        self.booking_id = booking_id
        self.service = service
        self.preview_dir = preview_dir
        self.created_document = None
        self.source_offer_id: int | None = None
        self.setWindowTitle(f"{kind} erstellen")
        self.setMinimumSize(900, 480)
        self.resize(1040, 560)
        self._build_ui()
        self._load_defaults()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)
        layout.addWidget(QLabel(f"{self.kind} erstellen", objectName="DialogTitle"))
        info = QLabel(
            "Positionen und Steuersätze bearbeiten. Die Vorschau ist unverbindlich; erst "
            "'Verbindlich erstellen' vergibt eine Dokumentnummer."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ("Leistung", "Menge", "Einheit", "E-Preis brutto", "Steuersatz")
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in range(1, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(1, 125)
        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 170)
        self.table.setColumnWidth(4, 130)
        layout.addWidget(self.table, 1)

        position_actions = QHBoxLayout()
        add_button = QPushButton("+ Position")
        remove_button = QPushButton("Position entfernen")
        position_actions.addWidget(add_button)
        position_actions.addWidget(remove_button)
        position_actions.addStretch(1)
        self.total_label = QLabel()
        self.total_label.setObjectName("StatusBadge")
        position_actions.addWidget(self.total_label)
        layout.addLayout(position_actions)

        actions = QHBoxLayout()
        preview_button = QPushButton("PDF-Vorschau")
        cancel_button = QPushButton("Abbrechen")
        create_button = QPushButton("Verbindlich erstellen")
        create_button.setProperty("primary", True)
        actions.addWidget(preview_button)
        actions.addStretch(1)
        actions.addWidget(cancel_button)
        actions.addWidget(create_button)
        layout.addLayout(actions)

        add_button.clicked.connect(lambda: self._add_row())
        remove_button.clicked.connect(self._remove_selected_row)
        preview_button.clicked.connect(self._preview)
        cancel_button.clicked.connect(self.reject)
        create_button.clicked.connect(self._create)
        self.table.itemChanged.connect(lambda _item: self._update_total())

    def _load_defaults(self) -> None:
        try:
            if isinstance(self.service, InvoiceService):
                items, self.source_offer_id = self.service.default_line_items(self.booking_id)
            else:
                items = self.service.default_line_items(self.booking_id)
            for item in items:
                self._add_row(item)
        except Exception as error:
            QMessageBox.critical(self, f"{self.kind} nicht möglich", str(error))
            self.reject()

    def _add_row(self, item: DocumentLineItem | None = None) -> None:
        row = self.table.rowCount()
        with QSignalBlocker(self.table):
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(item.description if item else ""))
            if isinstance(self.booking_id, tuple) and row < len(self.booking_id):
                cell = self.table.item(row, 0)
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                cell.setToolTip(cell.text())
            quantity = QDoubleSpinBox()
            quantity.setDecimals(2)
            quantity.setRange(0.01, 999999.00)
            quantity.setMinimumWidth(115)
            quantity.setValue(float(item.quantity if item else Decimal("1.00")))
            quantity.valueChanged.connect(self._update_total)
            self.table.setCellWidget(row, 1, quantity)
            self.table.setItem(row, 2, QTableWidgetItem(item.unit if item else "Stk."))
            unit_gross = QDoubleSpinBox()
            unit_gross.setDecimals(2)
            unit_gross.setRange(0.00, 99999999.99)
            unit_gross.setSuffix(" €")
            unit_gross.setMinimumWidth(160)
            unit_gross.setValue(float(item.unit_gross if item else Decimal("0.00")))
            unit_gross.valueChanged.connect(self._update_total)
            self.table.setCellWidget(row, 3, unit_gross)
            tax = QComboBox()
            tax.setEditable(True)
            tax.setMinimumWidth(120)
            tax.addItems(("0,00 %", "7,00 %", "19,00 %"))
            rate = item.tax_rate if item else Decimal("7.00")
            tax.setCurrentText(f"{rate:.2f} %".replace(".", ","))
            tax.currentTextChanged.connect(self._update_total)
            self.table.setCellWidget(row, 4, tax)
        self._update_total()

    def _remove_selected_row(self) -> None:
        row = self.table.currentRow()
        if isinstance(self.booking_id, tuple) and 0 <= row < len(self.booking_id):
            QMessageBox.information(self, "Sammelrechnung", "Apartmentpositionen bleiben erhalten.")
            return
        if row >= 0:
            self.table.removeRow(row)
            self._update_total()

    def line_items(self) -> list[DocumentLineItem]:
        items = []
        for row in range(self.table.rowCount()):
            description_item = self.table.item(row, 0)
            unit_item = self.table.item(row, 2)
            quantity = self.table.cellWidget(row, 1)
            unit_gross = self.table.cellWidget(row, 3)
            tax = self.table.cellWidget(row, 4)
            tax_text = tax.currentText().replace("%", "").replace(",", ".").strip()
            items.append(
                DocumentLineItem(
                    description=description_item.text() if description_item else "",
                    quantity=Decimal(str(quantity.value())),
                    unit=unit_item.text() if unit_item else "",
                    unit_gross=Decimal(str(unit_gross.value())),
                    tax_rate=Decimal(tax_text),
                )
            )
        if not items:
            raise ValueError("Bitte mindestens eine Position hinzufügen.")
        return items

    def _update_total(self, *_args: object) -> None:
        try:
            net, tax, gross = totals(self.line_items())
            self.total_label.setText(
                f"Netto {net:.2f} € · MwSt. {tax:.2f} € · Gesamt {gross:.2f} €".replace(
                    ".", ","
                )
            )
        except (ValueError, ArithmeticError):
            self.total_label.setText("Positionen prüfen")

    def _preview(self) -> None:
        try:
            path = self.preview_dir / f"Vorschau-{self.kind}.pdf"
            if isinstance(self.service, InvoiceService):
                self.service.preview_invoice(self.booking_id, self.line_items(), path)
            else:
                self.service.preview_offer(self.booking_id, self.line_items(), path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        except Exception as error:
            QMessageBox.critical(self, "Vorschau fehlgeschlagen", str(error))

    def _create(self) -> None:
        try:
            items = self.line_items()
        except Exception as error:
            QMessageBox.warning(self, "Positionen prüfen", str(error))
            return
        if (
            QMessageBox.question(
                self,
                f"{self.kind} verbindlich erstellen",
                "Jetzt wird eine fortlaufende Nummer vergeben. Das Dokument kann danach "
                "nicht mehr geändert werden. Fortfahren?",
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            if isinstance(self.service, InvoiceService):
                self.created_document = self.service.create_invoice(
                    self.booking_id,
                    line_items=items,
                    source_offer_id=self.source_offer_id,
                )
            else:
                self.created_document = self.service.create_offer(
                    self.booking_id, line_items=items
                )
            self.accept()
        except Exception as error:
            QMessageBox.critical(self, f"{self.kind} fehlgeschlagen", str(error))
