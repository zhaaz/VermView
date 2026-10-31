from decimal import Decimal

import pytest
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import AuditEvent, Invoice
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.invoice_service import InvoiceService
from vermview.ui.booking_dialog import BookingDialog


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
