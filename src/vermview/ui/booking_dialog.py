from __future__ import annotations

import json
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QScrollArea,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Booking, Customer
from vermview.services.booking_service import (
    CREATABLE_STATUSES,
    STATUS_TRANSITIONS,
    BookingData,
    BookingService,
)
from vermview.services.customer_service import CustomerService
from vermview.services.document_integrity import DocumentIntegrityError, verify_document
from vermview.services.invoice_service import InvoiceService
from vermview.services.offer_service import OfferService
from vermview.ui.application_settings import BOOKING_COLORS, load_booking_colors
from vermview.ui.customer_dialog import CustomerDialog
from vermview.ui.search_combo import SearchCombo
from vermview.ui.date_input import DateInput
from vermview.ui.document_editor_dialog import DocumentEditorDialog

STATUS_OPTIONS = (
    ("Anfrage", "offer"),
    ("Reservierung (Altbestand)", "reserved"),
    ("Buchung", "booked"),
    ("Ausgecheckt", "completed"),
    ("Storniert", "cancelled"),
)
STATUS_LABELS = dict((value, label) for label, value in STATUS_OPTIONS)
DELETED_RESULT = 2


class BookingDialog(QDialog):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        apartments: list[Apartment],
        customers: list[Customer],
        booking: Booking | None = None,
        parent: QWidget | None = None,
        *,
        initial_apartment_id: int | None = None,
        initial_arrival_date: date | None = None,
        initial_departure_date: date | None = None,
    ) -> None:
        super().__init__(parent)
        self.booking_service = BookingService(session_factory)
        self.customer_service = CustomerService(session_factory)
        database_path = Path(str(session_factory.kw["bind"].url.database))
        document_root = database_path.parent.parent / "documents"
        self.offer_service = OfferService(session_factory, document_root / "offers")
        self.invoice_service = InvoiceService(session_factory, document_root / "invoices")
        self.customers = customers
        self.booking = booking
        self.is_invoiced = booking is not None and self.booking_service.has_invoice(booking.id)
        self.setWindowTitle("Vorgang bearbeiten" if booking else "Vorgang anlegen")
        self.setMinimumSize(760, 560)
        self.resize(1040, min(820, self.screen().availableGeometry().height() - 70))
        self._build_ui(apartments, customers)
        if booking is not None:
            self._load_booking(booking)
            if self.is_invoiced:
                self._lock_booking_fields()
        else:
            self._load_initial_values(
                apartment_id=initial_apartment_id,
                arrival_date=initial_arrival_date,
                departure_date=initial_departure_date,
            )

    def _build_ui(self, apartments: list[Apartment], customers: list[Customer]) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        title = QLabel(self.windowTitle(), objectName="DialogTitle")
        layout.addWidget(title)
        self.protection_label = QLabel(
            "Für diesen Vorgang wurde eine Rechnung ausgestellt. "
            "Die Vorgangsdaten sind geschützt."
        )
        self.protection_label.setWordWrap(True)
        self.protection_label.setObjectName("StatusBadge")
        self.protection_label.setVisible(self.is_invoiced)
        layout.addWidget(self.protection_label)

        self.tabs = QTabWidget()
        details_tab = QWidget()
        details_layout = QVBoxLayout(details_tab)
        details_layout.setContentsMargins(4, 10, 4, 4)
        details_layout.setSpacing(12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(details_tab)
        self.tabs.addTab(scroll, "Vorgang")

        assignment = QGroupBox("Vorgang und Zuordnung")
        assignment_form = QFormLayout(assignment)
        self.status = SearchCombo()
        allowed = STATUS_TRANSITIONS[self.booking.status] if self.booking else CREATABLE_STATUSES
        colors = load_booking_colors()

        def swatch(key):
            square = QPixmap(16, 16)
            square.fill(QColor(colors[key]))
            return QIcon(square)

        if self.booking and self.booking.status == "reserved":
            self.status.addItem(swatch("booked"), STATUS_LABELS["reserved"], "reserved")
        for key, (label, _) in BOOKING_COLORS.items():
            status = "booked" if key == "booking_com" else key
            if status in allowed:
                self.status.addItem(swatch(key), label, key)
        self.source = SearchCombo()
        self.source.addItem(swatch("booked"), "Direkt", "direct")
        self.source.addItem(swatch("booking_com"), "Booking.com", "booking_com")
        self.status.currentIndexChanged.connect(self._sync_source)
        self.source.currentIndexChanged.connect(self._sync_category)
        self.reservation_deadline_enabled = QCheckBox("Frist setzen")
        self.reservation_deadline = QDateEdit(QDate.currentDate().addDays(3))
        self.reservation_deadline.setCalendarPopup(True)
        self.reservation_deadline.setDisplayFormat("dd.MM.yyyy")
        deadline_row = QHBoxLayout()
        deadline_row.addWidget(self.reservation_deadline_enabled)
        deadline_row.addWidget(self.reservation_deadline)
        deadline_row.addStretch(1)
        self.apartment = SearchCombo()
        for item in apartments:
            self.apartment.addItem(f"{item.code} – {item.name}", item.id)
        self.customer = SearchCombo()
        for item in customers:
            self.customer.addItem(f"{item.customer_number} – {item.display_name}", item.id)
        assignment_form.addRow("Status*", self.status)
        assignment_form.addRow("Buchungsquelle*", self.source)
        assignment_form.addRow("Reservierungsfrist (Altbestand)", deadline_row)
        assignment_form.addRow("Unterkunft*", self.apartment)
        customer_row = QHBoxLayout()
        customer_row.setSpacing(8)
        self.new_customer_button = QPushButton("+ Neuer Kunde")
        self.new_customer_button.setAutoDefault(False)
        self.new_customer_button.clicked.connect(self._create_customer)
        customer_row.addWidget(self.customer, 1)
        customer_row.addWidget(self.new_customer_button)
        assignment_form.addRow("Kunde*", customer_row)
        assignment_form.setRowVisible(2, self.booking is not None and self.booking.status == "reserved")
        details_layout.addWidget(assignment)

        customer_group = QGroupBox("Kundendaten")
        customer_layout = QHBoxLayout(customer_group)
        self.open_customer_button = QPushButton("Kundendaten öffnen")
        self.customer_details = QLabel()
        self.customer_details.setWordWrap(True)
        self.customer_details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        customer_layout.addWidget(self.customer_details, 1)
        customer_layout.addWidget(self.open_customer_button, 0)
        details_layout.addWidget(customer_group)

        detail_columns = QHBoxLayout()
        stay = QGroupBox("Aufenthalt")
        stay_form = QFormLayout(stay)
        self.arrival_date = DateInput(QDate.currentDate())
        self.departure_date = DateInput(QDate.currentDate().addDays(1))
        date_row = QHBoxLayout()
        date_row.addWidget(QLabel("Anreise"))
        date_row.addWidget(self.arrival_date, 1)
        date_row.addWidget(QLabel("Abreise"))
        date_row.addWidget(self.departure_date, 1)
        self.guest_name = QLineEdit()
        self.guest_name.setPlaceholderText("Leer lassen, wenn identisch mit dem Kunden")
        self.guest_count = QSpinBox()
        self.guest_count.setRange(1, 100)
        self.guest_count.setValue(1)
        stay_form.addRow("Zeitraum*", date_row)
        stay_form.addRow("Abweichender Gast", self.guest_name)
        stay_form.addRow("Gäste*", self.guest_count)
        detail_columns.addWidget(stay, 1)

        commercial = QGroupBox("Vereinbarung")
        commercial_form = QFormLayout(commercial)
        self.total_gross = QDoubleSpinBox()
        self.total_gross.setDecimals(2)
        self.total_gross.setRange(0, 999_999_999.99)
        self.total_gross.setSingleStep(10)
        self.total_gross.setSuffix(" €")
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Interne Notizen zum Vorgang")
        self.notes.setMaximumHeight(70)
        self.price_mode = SearchCombo()
        self.price_mode.addItems(["Pauschal", "Pro Nacht"])
        self.nightly = QDoubleSpinBox()
        self.nightly.setRange(0, self.total_gross.maximum())
        self.nightly.setSuffix(" €")
        self.nightly.hide()
        price_row = QHBoxLayout()
        price_row.addWidget(self.price_mode)
        price_row.addWidget(self.nightly)
        commercial_form.addRow("Preis brutto", price_row)
        commercial_form.addRow("Gesamtpreis brutto*", self.total_gross)
        self.price_mode.currentIndexChanged.connect(self._switch_price)
        self.nightly.valueChanged.connect(self._reprice)
        self.arrival_date.dateChanged.connect(self._reprice)
        self.departure_date.dateChanged.connect(self._reprice)
        commercial_form.addRow("Notizen", self.notes)
        detail_columns.addWidget(commercial, 1)
        for form in (assignment_form, stay_form, commercial_form):
            form.setVerticalSpacing(10)
            form.setHorizontalSpacing(14)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        for field in details_tab.findChildren(QComboBox):
            field.setMinimumHeight(max(32, field.sizeHint().height()))
        self.notes.setMinimumHeight(60)
        details_layout.addLayout(detail_columns)
        details_layout.addStretch(1)

        if self.booking is not None:
            self._add_documents_tab()
            self._add_history_tab()
        layout.addWidget(self.tabs, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        self.save_button.setText("Speichern")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        if self.booking is not None:
            self.delete_button = buttons.addButton(
                "Vorgang löschen", QDialogButtonBox.ButtonRole.DestructiveRole
            )
            self.delete_button.clicked.connect(self._delete_booking)
            if self.is_invoiced:
                self.delete_button.setEnabled(False)
        if self.is_invoiced:
            self.save_button.setEnabled(False)
        self.invoice_requested = False
        if not self.is_invoiced:
            self.quick_invoice = buttons.addButton(
                "Rechnung erstellen", QDialogButtonBox.ButtonRole.ActionRole
            )
            self.quick_invoice.clicked.connect(self._request_invoice)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        self.customer.currentIndexChanged.connect(self._update_customer_details)
        self.status.currentIndexChanged.connect(self._update_reservation_deadline)
        self.reservation_deadline_enabled.toggled.connect(
            self._update_reservation_deadline
        )
        self.open_customer_button.clicked.connect(self._open_customer)
        layout.addWidget(buttons)
        self._update_customer_details()
        self._update_reservation_deadline()

    def _sync_source(self) -> None:
        category = self.status.currentData()
        if category in ("booked", "booking_com"):
            self._select(self.source, "booking_com" if category == "booking_com" else "direct")

    def _sync_category(self) -> None:
        if self.status.currentData() in ("booked", "booking_com"):
            self._select(self.status, self._confirmed_category())

    def _confirmed_category(self) -> str:
        return "booking_com" if self.source.currentData() == "booking_com" else "booked"

    def _request_invoice(self) -> None:
        status = self.status.currentData()
        if status == "cancelled":
            QMessageBox.information(self, "Storno", "Stornierte Vorgänge sind nicht abrechenbar.")
            return
        if status in ("offer", "reserved"):
            if QMessageBox.question(
                self, "Buchung bestätigen",
                "Als verbindliche Buchung speichern und die Rechnung vorbereiten?",
            ) != QMessageBox.StandardButton.Yes:
                return
            self._select(self.status, self._confirmed_category())
        elif self.booking and self.booking_data() == BookingService.data_from_booking(self.booking):
            self._create_invoice()
            return
        elif QMessageBox.question(
            self, "Speichern", "Buchung speichern und die Rechnung vorbereiten?"
        ) != QMessageBox.StandardButton.Yes:
            return
        self.invoice_requested = True
        self._validate_and_accept()
        if self.result() != QDialog.DialogCode.Accepted:
            self.invoice_requested = False

    def invoice_after_save(self, booking_id: int) -> None:
        if not self.invoice_requested:
            return
        editor = DocumentEditorDialog(
            kind="Rechnung", booking_id=booking_id, service=self.invoice_service,
            preview_dir=self.invoice_service.preview_dir, parent=self.parentWidget(),
        )
        if editor.exec() == QDialog.DialogCode.Accepted:
            QMessageBox.information(
                self.parentWidget(), "Rechnung erstellt",
                f"Die Rechnung {editor.created_document.invoice_number} wurde als PDF gespeichert.",
            )

    def _nights(self):
        return max(1, self.arrival_date.date().daysTo(self.departure_date.date()))

    def _switch_price(self):
        active = self.price_mode.currentIndex() == 1
        self.nightly.setVisible(active)
        self.total_gross.setReadOnly(active)
        if active:
            self.nightly.setValue(self.total_gross.value() / self._nights())
            self._reprice()

    def _reprice(self):
        if self.price_mode.currentIndex():
            self.total_gross.setValue(self.nightly.value() * self._nights())

    def _lock_booking_fields(self) -> None:
        for field in (
            self.status,
            self.source,
            self.apartment,
            self.customer,
            self.new_customer_button,
            self.arrival_date,
            self.departure_date,
            self.guest_name,
            self.guest_count,
            self.price_mode,
            self.nightly,
            self.total_gross,
            self.notes,
            self.reservation_deadline_enabled,
            self.reservation_deadline,
        ):
            field.setEnabled(False)

    def _add_history_tab(self) -> None:
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        history_layout.setContentsMargins(4, 10, 4, 4)
        history_layout.addWidget(QLabel("Änderungen an diesem Vorgang in zeitlicher Reihenfolge."))
        self.history_table = QTableWidget(0, 3)
        self.history_table.setHorizontalHeaderLabels(("Zeitpunkt", "Aktion", "Details"))
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.verticalHeader().setVisible(False)
        header = self.history_table.horizontalHeader()
        header.setStretchLastSection(True)
        header.resizeSection(0, 145)
        header.resizeSection(1, 100)
        history_layout.addWidget(self.history_table)
        self.tabs.addTab(history_tab, "Historie")
        self._load_history()

    def _add_documents_tab(self) -> None:
        documents_tab = QWidget()
        documents_layout = QVBoxLayout(documents_tab)
        documents_layout.setContentsMargins(4, 10, 4, 4)
        documents_layout.setSpacing(10)
        self.document_status = QLabel()
        self.document_status.setWordWrap(True)
        documents_layout.addWidget(self.document_status)

        self.documents_table = QTableWidget(0, 4)
        self.documents_table.setHorizontalHeaderLabels(
            ("Art", "Nummer", "Erstellt", "Betrag")
        )
        self.documents_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.documents_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.documents_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.documents_table.verticalHeader().setVisible(False)
        header = self.documents_table.horizontalHeader()
        header.setStretchLastSection(True)
        documents_layout.addWidget(self.documents_table, 1)

        actions = QHBoxLayout()
        self.create_offer_button = QPushButton("Angebot erstellen")
        self.create_invoice_button = QPushButton("Rechnung erstellen")
        self.cancel_invoice_button = QPushButton("Rechnung stornieren")
        self.open_document_button = QPushButton("PDF öffnen")
        actions.addWidget(self.create_offer_button)
        actions.addWidget(self.create_invoice_button)
        actions.addWidget(self.cancel_invoice_button)
        actions.addStretch(1)
        actions.addWidget(self.open_document_button)
        documents_layout.addLayout(actions)

        self.create_offer_button.clicked.connect(self._create_offer)
        self.create_invoice_button.clicked.connect(self._create_invoice)
        self.cancel_invoice_button.clicked.connect(self._cancel_invoice)
        self.open_document_button.clicked.connect(self._open_document)
        self.documents_table.itemDoubleClicked.connect(lambda _item: self._open_document())
        self.documents_table.itemSelectionChanged.connect(self._update_document_actions)
        self.tabs.addTab(documents_tab, "Dokumente")
        self._refresh_documents()

    def _refresh_documents(self) -> None:
        if self.booking is None:
            return
        offers = self.offer_service.list_offers(self.booking.id)
        invoice = self.invoice_service.get_invoice_for_booking(self.booking.id)
        documents = [
            (
                "Angebot",
                item.offer_number,
                item.issued_at,
                item.gross_amount,
                item.pdf_path,
                item.document_hash,
                None,
            )
            for item in offers
        ]
        if invoice is not None:
            documents.append(
                (
                    "Rechnung",
                    invoice.invoice_number,
                    invoice.issued_at,
                    invoice.gross_amount,
                    invoice.pdf_path,
                    invoice.document_hash,
                    invoice.id,
                )
            )
            if invoice.cancellation is not None:
                cancellation = invoice.cancellation
                documents.append(
                    (
                        "Stornorechnung",
                        cancellation.cancellation_number,
                        cancellation.issued_at,
                        cancellation.gross_amount,
                        cancellation.pdf_path,
                        cancellation.document_hash,
                        None,
                    )
                )
        documents.sort(key=lambda item: item[2], reverse=True)
        self.documents_table.setRowCount(len(documents))
        for row, (
            kind,
            number,
            issued_at,
            amount,
            pdf_path,
            document_hash,
            invoice_id,
        ) in enumerate(documents):
            values = (
                kind,
                number,
                issued_at.strftime("%d.%m.%Y"),
                f"{amount:.2f} €".replace(".", ","),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, pdf_path)
                    item.setData(Qt.ItemDataRole.UserRole + 1, invoice_id)
                    item.setData(Qt.ItemDataRole.UserRole + 2, document_hash)
                self.documents_table.setItem(row, column, item)
        if len(offers) == 1:
            offer_status = "1 Angebot erstellt"
        elif offers:
            offer_status = f"{len(offers)} Angebote erstellt"
        else:
            offer_status = "Kein Angebot erstellt"
        if invoice is None:
            invoice_status = "Keine Rechnung erstellt"
        elif invoice.cancellation is not None:
            invoice_status = f"Rechnung {invoice.invoice_number} storniert"
        else:
            invoice_status = f"Rechnung {invoice.invoice_number} erstellt"
        self.document_status.setText(f"{offer_status} · {invoice_status}")
        self.is_invoiced = invoice is not None
        self._update_document_actions()

    def _update_document_actions(self) -> None:
        if self.booking is None:
            return
        self.open_document_button.setEnabled(self.documents_table.currentRow() >= 0)
        self.create_offer_button.setEnabled(
            self.booking.status in ("offer", "reserved", "booked") and not self.is_invoiced
        )
        self.create_invoice_button.setEnabled(
            self.booking.status in ("booked", "completed") and not self.is_invoiced
        )
        invoice = self.invoice_service.get_invoice_for_booking(self.booking.id)
        self.cancel_invoice_button.setEnabled(
            invoice is not None and invoice.cancellation is None
        )

    def _create_offer(self) -> None:
        if self.booking is None or self._warn_unsaved_document_data():
            return
        dialog = DocumentEditorDialog(
            kind="Angebot",
            booking_id=self.booking.id,
            service=self.offer_service,
            preview_dir=self.offer_service.preview_dir,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            offer = dialog.created_document
            self._refresh_documents()
            QMessageBox.information(
                self,
                "Angebot erstellt",
                f"Das Angebot {offer.offer_number} wurde als PDF gespeichert.",
            )

    def _create_invoice(self) -> None:
        if self.booking is None or self._warn_unsaved_document_data():
            return
        dialog = DocumentEditorDialog(
            kind="Rechnung",
            booking_id=self.booking.id,
            service=self.invoice_service,
            preview_dir=self.invoice_service.preview_dir,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            invoice = dialog.created_document
            self._refresh_documents()
            self.protection_label.setVisible(True)
            self._lock_booking_fields()
            if hasattr(self, "quick_invoice"):
                self.quick_invoice.hide()
            self.save_button.setEnabled(False)
            self.delete_button.setEnabled(False)
            QMessageBox.information(
                self,
                "Rechnung erstellt",
                f"Die Rechnung {invoice.invoice_number} wurde als PDF gespeichert.",
            )

    def _cancel_invoice(self) -> None:
        if self.booking is None:
            return
        invoice = self.invoice_service.get_invoice_for_booking(self.booking.id)
        if invoice is None or invoice.cancellation is not None:
            return
        reason, accepted = QInputDialog.getText(
            self,
            "Rechnung stornieren",
            "Stornierungsgrund (optional):",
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
            cancellation = self.invoice_service.cancel_invoice(invoice.id, reason=reason)
            self._refresh_documents()
            QMessageBox.information(
                self,
                "Rechnung storniert",
                f"Die Stornorechnung {cancellation.cancellation_number} wurde gespeichert.",
            )
        except Exception as error:
            QMessageBox.critical(self, "Stornierung fehlgeschlagen", str(error))

    def _open_document(self) -> None:
        row = self.documents_table.currentRow()
        if row < 0:
            return
        path = Path(self.documents_table.item(row, 0).data(Qt.ItemDataRole.UserRole))
        expected_hash = self.documents_table.item(row, 0).data(Qt.ItemDataRole.UserRole + 2)
        try:
            verify_document(path, expected_hash)
        except DocumentIntegrityError as error:
            QMessageBox.warning(self, "PDF-Integrität nicht bestätigt", str(error))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _warn_unsaved_document_data(self) -> bool:
        if self.booking is None:
            return True
        stored = self.booking_service.get_booking(self.booking.id)
        current = self.booking_data()
        has_changes = stored is None or any(
            (
                stored.status != current.status,
                stored.source != current.source,
                stored.apartment_id != current.apartment_id,
                stored.customer_id != current.customer_id,
                stored.arrival_date != current.arrival_date,
                stored.departure_date != current.departure_date,
                stored.total_gross != current.total_gross,
                (stored.guest_name or None) != current.guest_name,
                stored.guest_count != current.guest_count,
                (stored.notes or None) != current.notes,
            )
        )
        if has_changes:
            QMessageBox.warning(
                self,
                "Änderungen zuerst speichern",
                "Dokumente verwenden den gespeicherten Vorgangsstand. Bitte die Änderungen "
                "zuerst speichern und den Vorgang anschließend erneut öffnen.",
            )
        return has_changes

    def _load_history(self) -> None:
        if self.booking is None:
            return
        action_labels = {
            "created": "Angelegt",
            "updated": "Geändert",
            "deleted": "Gelöscht",
        }
        events = self.booking_service.list_history(self.booking.id)
        self.history_table.setRowCount(len(events))
        for row, event in enumerate(events):
            details = event.summary
            try:
                changes = json.loads(event.changes_json or "{}")
                status_change = changes.get("status")
                if isinstance(status_change, dict):
                    old = STATUS_LABELS.get(status_change.get("old"), status_change.get("old"))
                    new = STATUS_LABELS.get(status_change.get("new"), status_change.get("new"))
                    details = f"Status: {old} → {new}"
                elif isinstance(status_change, str):
                    details = f"Status: {STATUS_LABELS.get(status_change, status_change)}"
            except (TypeError, ValueError, json.JSONDecodeError):
                pass
            values = (
                event.occurred_at.strftime("%d.%m.%Y %H:%M"),
                action_labels.get(event.action, event.action),
                details,
            )
            for column, value in enumerate(values):
                self.history_table.setItem(row, column, QTableWidgetItem(value))

    def prefill_copy(self, original: Booking) -> None:
        self.setWindowTitle("Buchung kopieren")
        self.findChild(QLabel, "DialogTitle").setText(
            f"Kopie von {original.booking_number} – neuer Vorgang"
        )
        self._load_booking(original)
        self._select(self.status, self._confirmed_category() if original.status == "booked" else "offer")
        self.customer.setCurrentIndex(self.customer.findData(original.customer_id))
        self.apartment.setCurrentIndex(self.apartment.findData(original.apartment_id))
        self.reservation_deadline_enabled.setChecked(False)
        self.notes.clear()

    def _load_booking(self, booking: Booking) -> None:
        self._select(self.status, booking.status)
        self._select(self.source, booking.source)
        self._select(self.apartment, booking.apartment_id)
        self._select(self.customer, booking.customer_id)
        self.arrival_date.setDate(
            QDate(booking.arrival_date.year, booking.arrival_date.month, booking.arrival_date.day)
        )
        self.departure_date.setDate(
            QDate(
                booking.departure_date.year,
                booking.departure_date.month,
                booking.departure_date.day,
            )
        )
        self.guest_name.setText(booking.guest_name or "")
        self.guest_count.setValue(booking.guest_count)
        self.total_gross.setValue(float(booking.total_gross))
        self.notes.setPlainText(booking.notes or "")
        if booking.reservation_expires_at is not None:
            expires = booking.reservation_expires_at.date()
            self.reservation_deadline_enabled.setChecked(True)
            self.reservation_deadline.setDate(QDate(expires.year, expires.month, expires.day))
        self._update_reservation_deadline()

    def _load_initial_values(
        self,
        *,
        apartment_id: int | None,
        arrival_date: date | None,
        departure_date: date | None,
    ) -> None:
        if apartment_id is not None:
            self._select(self.apartment, apartment_id)
        if arrival_date is not None:
            self.arrival_date.setDate(QDate(*arrival_date.timetuple()[:3]))
        if departure_date is not None:
            self.departure_date.setDate(QDate(*departure_date.timetuple()[:3]))

    @staticmethod
    def _select(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _validate_and_accept(self) -> None:
        if self.apartment.currentData() is None:
            self._validation_error("Bitte zuerst eine aktive Unterkunft anlegen.", self.apartment)
            return
        if self.customer.currentData() is None:
            self._validation_error("Bitte zuerst einen aktiven Kunden anlegen.", self.customer)
            return
        if not self.arrival_date.date().isValid():
            self._validation_error("Bitte die Anreise als TT.MM.JJJJ eingeben.", self.arrival_date)
            return
        if not self.departure_date.date().isValid():
            self._validation_error(
                "Bitte die Abreise als TT.MM.JJJJ eingeben.", self.departure_date
            )
            return
        if self.arrival_date.date() > self.departure_date.date():
            self._validation_error(
                "Die Abreise darf nicht vor der Anreise liegen.", self.departure_date
            )
            return
        self.accept()

    def _selected_customer(self) -> Customer | None:
        customer_id = self.customer.currentData()
        return next((item for item in self.customers if item.id == customer_id), None)

    def _update_customer_details(self) -> None:
        customer = self._selected_customer()
        self.open_customer_button.setEnabled(customer is not None)
        if customer is None:
            self.customer_details.setText("Kein Kunde ausgewählt.")
            return
        customer_type = "Firma" if customer.customer_type == "company" else "Privatperson"
        address_line = " ".join(part for part in (customer.street, customer.house_number) if part)
        city_line = " ".join(part for part in (customer.postal_code, customer.city) if part)
        address = ", ".join(
            part
            for part in (address_line, customer.address_extra, city_line, customer.country)
            if part
        )
        rows = [
            f"{customer.customer_number} · {customer_type} · {customer.display_name} · "
            f"Ansprechpartner: {customer.contact_person or '–'}",
            f"E-Mail: {customer.email or '–'} · Telefon: {customer.phone or '–'} · "
            f"Mobil: {customer.mobile or '–'}",
            f"Anschrift: {address or '–'}",
            f"Notizen: {customer.notes or '–'}",
        ]
        self.customer_details.setText("\n".join(rows))

    def _update_reservation_deadline(self) -> None:
        is_reservation = self.status.currentData() == "reserved"
        self.reservation_deadline_enabled.setEnabled(is_reservation and not self.is_invoiced)
        if not is_reservation:
            self.reservation_deadline_enabled.setChecked(False)
        self.reservation_deadline.setEnabled(
            is_reservation
            and self.reservation_deadline_enabled.isChecked()
            and not self.is_invoiced
        )

    def _create_customer(self) -> None:
        dialog = CustomerDialog(parent=self)
        if dialog.exec() != CustomerDialog.DialogCode.Accepted:
            return
        try:
            customer = self.customer_service.create_customer(dialog.customer_data())
        except Exception as error:
            QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))
            return
        self.customers = [*self.customers, customer]
        self.customer.addItem(f"{customer.customer_number} – {customer.display_name}", customer.id)
        self.customer.setCurrentIndex(self.customer.count() - 1)
        self._update_customer_details()

    def _open_customer(self) -> None:
        customer = self._selected_customer()
        if customer is None:
            return
        current = self.customer_service.get_customer(customer.id)
        if current is None:
            QMessageBox.warning(self, "Nicht gefunden", "Der Kunde existiert nicht mehr.")
            return
        dialog = CustomerDialog(current, self)
        if dialog.exec() == CustomerDialog.DialogCode.Accepted:
            try:
                updated = self.customer_service.update_customer(current.id, dialog.customer_data())
                index = self.customer.findData(updated.id)
                self.customers = [
                    updated if item.id == updated.id else item for item in self.customers
                ]
                if index >= 0:
                    self.customer.setItemText(
                        index,
                        f"{updated.customer_number} – {updated.display_name}",
                    )
                self._update_customer_details()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _delete_booking(self) -> None:
        if self.booking is None:
            return
        if (
            QMessageBox.warning(
                self,
                "Vorgang endgültig löschen",
                f"Der Vorgang {self.booking.booking_number} wird dauerhaft gelöscht. "
                "Die Vorgangsnummer wird nicht erneut vergeben. Wirklich fortfahren?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.booking_service.delete_booking(self.booking.id)
            self.done(DELETED_RESULT)
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))

    def _validation_error(self, message: str, field: QWidget) -> None:
        QMessageBox.warning(self, "Eingabe prüfen", message)
        field.setFocus()

    def booking_data(self) -> BookingData:
        reservation_expires_at = None
        if (
            self.status.currentData() == "reserved"
            and self.reservation_deadline_enabled.isChecked()
        ):
            reservation_expires_at = datetime.combine(
                self.reservation_deadline.date().toPython(), time.max
            )
        return BookingData(
            apartment_id=self.apartment.currentData(),
            customer_id=self.customer.currentData(),
            status="booked" if self.status.currentData() == "booking_com" else self.status.currentData(),
            arrival_date=self.arrival_date.date().toPython(),
            departure_date=self.departure_date.date().toPython(),
            total_gross=Decimal(str(self.total_gross.value())).quantize(Decimal("0.01")),
            guest_name=self.guest_name.text().strip() or None,
            guest_count=self.guest_count.value(),
            notes=self.notes.toPlainText().strip() or None,
            reservation_expires_at=reservation_expires_at,
            source=self.source.currentData(),
        )
