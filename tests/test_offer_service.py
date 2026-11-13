from decimal import Decimal

import pytest
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import AuditEvent, Offer
from vermview.services.booking_service import BookingService
from vermview.services.offer_service import OfferService
from vermview.ui.booking_dialog import BookingDialog


def test_offer_creation_writes_versioned_pdf_and_snapshots(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    data_dir = tmp_path / "offer"
    create_demo_data(data_dir, comprehensive=True)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    booking_service = BookingService(session_factory)
    booking = next(
        item for item in booking_service.list_bookings() if item.status in ("offer", "reserved")
    )
    service = OfferService(session_factory, data_dir / "documents" / "offers")

    first = service.create_offer(booking.id)
    second = service.create_offer(booking.id)

    assert first.offer_number.startswith("A-")
    assert first.offer_number != second.offer_number
    assert first.gross_amount == booking.total_gross
    assert len(first.document_hash) == 64
    assert (data_dir / "documents" / "offers" / f"{first.offer_number}.pdf").exists()
    with session_factory() as session:
        stored = session.scalar(select(Offer).where(Offer.id == first.id))
        assert "Testvermietung" in stored.issuer_snapshot
        assert booking.customer.display_name in stored.customer_snapshot
        assert session.scalar(
            select(AuditEvent.id).where(
                AuditEvent.category == "offer", AuditEvent.entity_id == first.id
            )
        )

    with pytest.raises(ValueError, match="nicht endgültig gelöscht"):
        booking_service.delete_booking(booking.id)

    dialog = BookingDialog(
        session_factory,
        [booking.apartment],
        [booking.customer],
        booking,
    )
    assert dialog.document_status.text().startswith("2 Angebote erstellt")
    assert dialog.create_offer_button.isEnabled()
    assert dialog.create_invoice_button.isEnabled() is (booking.status == "booked")
    assert dialog.documents_table.rowCount() == 2
    assert dialog.documents_table.item(0, 3).text() == (
        f"{Decimal(booking.total_gross):.2f} €".replace(".", ",")
    )
