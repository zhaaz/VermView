from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import AuditEvent, Invoice, InvoiceCancellation
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.document_items import DocumentLineItem
from vermview.services.invoice_service import InvoiceService
from vermview.services.offer_service import OfferService
from vermview.ui.booking_dialog import BookingDialog
from vermview.ui.invoice_page import InvoicePage


def test_invoice_creation_writes_pdf_snapshots_and_locks_booking(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    data_dir = tmp_path / "invoice"
    create_demo_data(data_dir, comprehensive=True)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = InvoiceService(session_factory, data_dir / "documents" / "invoices")
    booking = service.list_eligible_bookings()[0]

    invoice = service.create_invoice(booking.id, tax_rate=Decimal("7.00"))

    assert invoice.invoice_number.startswith("R-")
    assert invoice.gross_amount > Decimal("0.00")
    assert invoice.tax_rate == Decimal("7.00")
    assert invoice.net_amount + invoice.tax_amount == invoice.gross_amount
    assert len(invoice.document_hash) == 64
    assert (data_dir / "documents" / "invoices" / f"{invoice.invoice_number}.pdf").exists()
    with session_factory() as session:
        stored = session.scalar(select(Invoice).where(Invoice.id == invoice.id))
        assert "Testvermietung" in stored.issuer_snapshot
        assert session.scalar(
            select(AuditEvent.id).where(
                AuditEvent.category == "invoice", AuditEvent.entity_id == invoice.id
            )
        )

    with pytest.raises(ValueError, match="bereits eine Rechnung"):
        service.create_invoice(booking.id)

    booking_service = BookingService(session_factory)
    with pytest.raises(ValueError, match="gegen Änderungen geschützt"):
        booking_service.update_booking(
            booking.id,
            BookingData(
                apartment_id=booking.apartment_id,
                customer_id=booking.customer_id,
                status=booking.status,
                arrival_date=booking.arrival_date,
                departure_date=booking.departure_date,
                total_gross=booking.total_gross,
                guest_name=booking.guest_name,
                guest_count=booking.guest_count,
                notes="Darf nicht geändert werden",
            ),
        )
    with pytest.raises(ValueError, match="gegen Änderungen geschützt"):
        booking_service.delete_booking(booking.id)

    locked_booking = booking_service.get_booking(booking.id)
    dialog = BookingDialog(
        session_factory,
        [locked_booking.apartment],
        [locked_booking.customer],
        locked_booking,
    )
    assert dialog.is_invoiced is True
    assert dialog.save_button.isEnabled() is False
    assert dialog.delete_button.isEnabled() is False
    assert dialog.status.isEnabled() is False


def test_invoice_preview_offer_positions_and_cancellation(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    data_dir = tmp_path / "document-flow"
    create_demo_data(data_dir, comprehensive=True)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    invoice_service = InvoiceService(
        session_factory, data_dir / "documents" / "invoices"
    )
    offer_service = OfferService(session_factory, data_dir / "documents" / "offers")
    booking = next(
        item for item in invoice_service.list_eligible_bookings() if item.status == "booked"
    )
    positions = [
        DocumentLineItem(
            "Übernachtung",
            Decimal("2"),
            "Nächte",
            Decimal("100.00"),
            Decimal("7.00"),
        ),
        DocumentLineItem(
            "Zusatzleistung",
            Decimal("1"),
            "Stk.",
            Decimal("23.80"),
            Decimal("19.00"),
        ),
    ]
    offer = offer_service.create_offer(booking.id, line_items=positions)
    defaults, source_offer_id = invoice_service.default_line_items(booking.id)
    assert defaults == positions
    assert source_offer_id == offer.id

    preview_path = data_dir / "documents" / "previews" / "invoice.pdf"
    invoice_service.preview_invoice(booking.id, defaults, preview_path)
    assert preview_path.exists()
    with session_factory() as session:
        assert session.scalar(select(Invoice).where(Invoice.booking_id == booking.id)) is None

    invoice = invoice_service.create_invoice(
        booking.id, line_items=defaults, source_offer_id=source_offer_id
    )
    assert invoice.source_offer_id == offer.id
    assert invoice.net_amount == Decimal("206.92")
    assert invoice.tax_amount == Decimal("16.88")
    assert invoice.gross_amount == Decimal("223.80")

    cancellation = invoice_service.cancel_invoice(invoice.id, reason="Teststorno")
    assert cancellation.cancellation_number.startswith("S-")
    assert cancellation.gross_amount == Decimal("-223.80")
    assert Path(cancellation.pdf_path).exists()
    with session_factory() as session:
        stored = session.scalar(
            select(InvoiceCancellation).where(
                InvoiceCancellation.invoice_id == invoice.id
            )
        )
        assert stored.reason == "Teststorno"
    with pytest.raises(ValueError, match="bereits storniert"):
        invoice_service.cancel_invoice(invoice.id)


def test_invoice_payment_status_is_editable_audited_and_locked_after_cancellation(
    tmp_path,
) -> None:
    data_dir = tmp_path / "invoice-payment"
    create_demo_data(data_dir, comprehensive=True)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = InvoiceService(session_factory, data_dir / "documents" / "invoices")
    booking = service.list_eligible_bookings()[0]
    invoice = service.create_invoice(booking.id)
    assert invoice.payment_status == "open"

    payment_date = date(2026, 12, 2)
    updated = service.update_payment(
        invoice.id,
        status="partial",
        paid_at=payment_date,
        note="Erste Teilzahlung",
    )
    assert updated.payment_status == "partial"
    assert updated.paid_at == payment_date
    assert updated.payment_note == "Erste Teilzahlung"
    with session_factory() as session:
        event = session.scalar(
            select(AuditEvent).where(
                AuditEvent.entity_id == invoice.id,
                AuditEvent.action == "payment_updated",
            )
        )
        assert "partial" in event.changes_json

    service.cancel_invoice(invoice.id)
    with pytest.raises(ValueError, match="stornierten Rechnung"):
        service.update_payment(invoice.id, status="paid")


def test_invoice_page_filters_by_customer_and_payment_status(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    data_dir = tmp_path / "invoice-search"
    create_demo_data(data_dir, comprehensive=True)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = InvoiceService(session_factory, data_dir / "documents" / "invoices")
    booking = service.list_eligible_bookings()[0]
    invoice = service.create_invoice(booking.id)
    service.update_payment(invoice.id, status="paid")
    page = InvoicePage(session_factory, data_dir / "documents" / "invoices")

    page.search.setText(booking.customer.display_name)
    assert not page.table.isRowHidden(0)
    assert page.empty_label.isHidden()
    page.search.setText("Bezahlt")
    assert not page.table.isRowHidden(0)
    page.search.setText("gibt-es-nicht")
    assert page.table.isRowHidden(0)
    assert not page.empty_label.isHidden()
