from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models.invoice import invoice_bookings
from vermview.models import (
    AuditEvent,
    Booking,
    BusinessProfile,
    Invoice,
    InvoiceCancellation,
    Offer,
)
from vermview.services.document_items import (
    DocumentLineItem,
    items_from_snapshot,
    snapshot_json,
    totals,
    validate_line_items,
)
from vermview.services.document_pdf import render_document_pdf
from vermview.services.number_sequence_service import next_number
from vermview.services.offer_service import OfferService


class InvoiceService:
    PAYMENT_STATUSES = {"open", "partial", "paid"}
    def __init__(self, session_factory: sessionmaker[Session], document_dir: Path) -> None:
        self._session_factory = session_factory
        self._document_dir = document_dir

    @property
    def preview_dir(self) -> Path:
        return self._document_dir.parent / "previews"

    def list_invoices(self) -> list[Invoice]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Invoice)
                    .options(
                        selectinload(Invoice.bookings).selectinload(Booking.apartment),
                        selectinload(Invoice.booking).selectinload(Booking.customer),
                        selectinload(Invoice.booking).selectinload(Booking.apartment),
                        selectinload(Invoice.cancellation),
                    )
                    .order_by(Invoice.issued_at.desc(), Invoice.invoice_number.desc())
                )
            )

    def get_invoice_for_booking(self, booking_id: int) -> Invoice | None:
        with self._session_factory() as session:
            return session.scalar(
                select(Invoice)
                .options(selectinload(Invoice.cancellation))
                .join(invoice_bookings).where(invoice_bookings.c.booking_id == booking_id)
            )

    def list_eligible_bookings(self) -> list[Booking]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Booking)
                    .options(selectinload(Booking.customer), selectinload(Booking.apartment))
                    .outerjoin(invoice_bookings, invoice_bookings.c.booking_id == Booking.id)
                    .where(
                        Booking.status.in_(("booked", "completed")),
                        invoice_bookings.c.invoice_id.is_(None),
                        ~Booking.booking_number.startswith("LG-R-"),
                    )
                    .order_by(Booking.arrival_date, Booking.booking_number)
                )
            )

    def _group(self, session, ids, items=None):
        keys = ids if isinstance(ids, tuple) else (ids,)
        if not keys or len(set(keys)) != len(keys):
            raise ValueError("Bitte unterschiedliche Buchungen markieren.")
        bookings = [self._get_booking(session, key) for key in keys]
        if len({b.customer_id for b in bookings}) != 1:
            raise ValueError("Alle Buchungen brauchen denselben Rechnungsempfänger.")
        if len({(b.arrival_date, b.departure_date) for b in bookings}) != 1:
            raise ValueError("Bitte Buchungen mit gleicher An- und Abreise auswählen.")
        if any(b.booking_number.startswith("LG-R-") for b in bookings):
            raise ValueError("Mindestens eine Buchung wurde bereits in Lodgit abgerechnet.")
        if session.scalar(select(invoice_bookings.c.invoice_id).where(
            invoice_bookings.c.booking_id.in_(keys)
        )):
            raise ValueError("Für mindestens einen Vorgang wurde bereits eine Rechnung ausgestellt.")
        if len(keys) > 1 and items is not None:
            if len(items) < len(keys) or any(
                item.description != self._description(b)
                for b, item in zip(bookings, items)
            ):
                raise ValueError("Die Apartmentpositionen haben sich geändert. Bitte neu öffnen.")
        return bookings

    @staticmethod
    def _description(b):
        return (
            f"{b.apartment.code} – {b.apartment.name} ({b.booking_number}), "
            f"{b.arrival_date:%d.%m.%Y} – {b.departure_date:%d.%m.%Y}"
        )

    def default_line_items(
        self, booking_id: int | tuple[int, ...], *, tax_rate: Decimal = Decimal("7.00")
    ) -> tuple[list[DocumentLineItem], int | None]:
        with self._session_factory() as session:
            if isinstance(booking_id, tuple):
                return [
                    DocumentLineItem(self._description(b), Decimal(1), "Pauschale",
                                     b.total_gross, b.tax_rate or tax_rate)
                    for b in self._group(session, booking_id)
                ], None
            booking = self._get_booking(session, booking_id)
            offer = session.scalar(
                select(Offer)
                .where(Offer.booking_id == booking_id)
                .order_by(Offer.issued_at.desc(), Offer.offer_number.desc())
            )
            if offer is not None:
                return items_from_snapshot(offer.line_items_snapshot), offer.id
            quantity = Decimal(booking.billable_nights)
            unit = "Nächte"
            if not quantity or (booking.total_gross * 100) % quantity:
                quantity, unit = Decimal(1), "Pauschale"
            return (
                [
                    DocumentLineItem(
                        description=(
                            f"Unterkunft {booking.apartment.code} - {booking.apartment.name}"
                        ),
                        quantity=quantity,
                        unit=unit,
                        unit_gross=booking.total_gross / quantity,
                        tax_rate=tax_rate,
                    )
                ],
                None,
            )

    def preview_invoice(
        self, booking_id: int | tuple[int, ...], line_items: list[DocumentLineItem], path: Path
    ) -> Path:
        items = validate_line_items(line_items)
        with self._session_factory() as session:
            bookings = self._group(session, booking_id, items)
            booking = bookings[0]
            profile = session.get(BusinessProfile, 1)
            OfferService._validate_profile(profile)
            render_document_pdf(
                path,
                kind="Rechnung",
                number=None,
                issued_at=datetime.now(UTC),
                service_start=booking.arrival_date,
                service_end=booking.departure_date,
                booking_number=", ".join(b.booking_number for b in bookings),
                customer=OfferService._customer_snapshot(booking),
                issuer=OfferService._issuer_snapshot(profile),
                items=items,
                footer=profile.invoice_footer,
                preview=True,
            )
        return path

    def create_invoice(
        self,
        booking_id: int | tuple[int, ...],
        *,
        tax_rate: Decimal = Decimal("0.00"),
        line_items: list[DocumentLineItem] | None = None,
        source_offer_id: int | None = None,
    ) -> Invoice:
        if tax_rate < 0 or tax_rate > 100:
            raise ValueError("Bitte einen gültigen Steuersatz auswählen.")
        if line_items is None:
            line_items, detected_offer_id = self.default_line_items(
                booking_id, tax_rate=tax_rate
            )
            source_offer_id = source_offer_id or detected_offer_id
        items = validate_line_items(line_items)
        created_path: Path | None = None
        try:
            with self._session_factory.begin() as session:
                bookings = self._group(session, booking_id, items)
                booking = bookings[0]
                if source_offer_id is not None and not session.scalar(
                    select(Offer.id).where(
                        Offer.id == source_offer_id, Offer.booking_id == booking_id
                    )
                ):
                    raise ValueError("Das zugrunde liegende Angebot gehört nicht zum Vorgang.")
                profile = session.get(BusinessProfile, 1)
                OfferService._validate_profile(profile)
                issued_at = datetime.now(UTC)
                invoice_number = next_number(
                    session,
                    sequence_name=f"invoice-{issued_at.year}",
                    prefix=f"R-{issued_at.year}",
                    width=4,
                )
                customer = OfferService._customer_snapshot(booking)
                issuer = OfferService._issuer_snapshot(profile)
                net_amount, tax_amount, gross_amount = totals(items)
                rates = {item.tax_rate for item in items}
                aggregate_rate = next(iter(rates)) if len(rates) == 1 else Decimal("0.00")
                invoice = Invoice(
                    invoice_number=invoice_number,
                    booking_id=booking.id,
                    source_offer_id=source_offer_id,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    net_amount=net_amount,
                    tax_rate=aggregate_rate,
                    tax_amount=tax_amount,
                    gross_amount=gross_amount,
                    customer_snapshot=json.dumps(customer, ensure_ascii=False),
                    issuer_snapshot=json.dumps(issuer, ensure_ascii=False),
                    line_items_snapshot=snapshot_json(items),
                    pdf_path="",
                    document_hash="",
                )
                session.add(invoice)
                session.flush()
                session.execute(invoice_bookings.insert(), [
                    {"booking_id": b.id, "invoice_id": invoice.id} for b in bookings
                ])
                created_path = self._document_dir / f"{invoice_number}.pdf"
                render_document_pdf(
                    created_path,
                    kind="Rechnung",
                    number=invoice_number,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    booking_number=", ".join(b.booking_number for b in bookings),
                    customer=customer,
                    issuer=issuer,
                    items=items,
                    footer=profile.invoice_footer,
                )
                invoice.pdf_path = str(created_path)
                invoice.document_hash = hashlib.sha256(created_path.read_bytes()).hexdigest()
                session.add(
                    AuditEvent(
                        category="invoice",
                        action="created",
                        entity_type="invoice",
                        entity_id=invoice.id,
                        summary=f"Rechnung {invoice_number} ausgestellt",
                        changes_json=json.dumps(
                            {"booking_id": booking.id, "booking_ids": [b.id for b in bookings], "gross_amount": str(gross_amount)}
                        ),
                        app_version=__version__,
                    )
                )
                return invoice
        except Exception:
            if created_path is not None and created_path.exists():
                created_path.unlink()
            raise

    def cancel_invoice(self, invoice_id: int, *, reason: str | None = None) -> InvoiceCancellation:
        created_path: Path | None = None
        try:
            with self._session_factory.begin() as session:
                invoice = session.scalar(
                    select(Invoice)
                    .options(
                        selectinload(Invoice.bookings).selectinload(Booking.apartment),
                        selectinload(Invoice.booking).selectinload(Booking.customer),
                        selectinload(Invoice.booking).selectinload(Booking.apartment),
                        selectinload(Invoice.cancellation),
                    )
                    .where(Invoice.id == invoice_id)
                )
                if invoice is None:
                    raise LookupError("Die Rechnung wurde nicht gefunden.")
                if invoice.cancellation is not None:
                    raise ValueError("Diese Rechnung wurde bereits storniert.")
                issued_at = datetime.now(UTC)
                number = next_number(
                    session,
                    sequence_name=f"cancellation-{issued_at.year}",
                    prefix=f"S-{issued_at.year}",
                    width=4,
                )
                items = items_from_snapshot(invoice.line_items_snapshot)
                customer = json.loads(invoice.customer_snapshot)
                issuer = json.loads(invoice.issuer_snapshot)
                cancellation = InvoiceCancellation(
                    cancellation_number=number,
                    invoice_id=invoice.id,
                    issued_at=issued_at,
                    reason=reason.strip() if reason and reason.strip() else None,
                    net_amount=-invoice.net_amount,
                    tax_amount=-invoice.tax_amount,
                    gross_amount=-invoice.gross_amount,
                    line_items_snapshot=invoice.line_items_snapshot,
                    pdf_path="",
                    document_hash="",
                )
                session.add(cancellation)
                session.flush()
                created_path = self._document_dir / f"{number}.pdf"
                render_document_pdf(
                    created_path,
                    kind="Stornorechnung",
                    number=number,
                    issued_at=issued_at,
                    service_start=invoice.service_start,
                    service_end=invoice.service_end,
                    booking_number=", ".join(b.booking_number for b in invoice.bookings),
                    customer=customer,
                    issuer=issuer,
                    items=items,
                    reference=f"Rechnung {invoice.invoice_number}",
                    reason=cancellation.reason,
                    reverse=True,
                )
                cancellation.pdf_path = str(created_path)
                cancellation.document_hash = hashlib.sha256(
                    created_path.read_bytes()
                ).hexdigest()
                session.add(
                    AuditEvent(
                        category="invoice",
                        action="cancelled",
                        entity_type="invoice",
                        entity_id=invoice.id,
                        summary=f"Rechnung {invoice.invoice_number} storniert ({number})",
                        changes_json=json.dumps({"reason": cancellation.reason}),
                        app_version=__version__,
                    )
                )
                return cancellation
        except Exception:
            if created_path is not None and created_path.exists():
                created_path.unlink()
            raise

    def update_payment(
        self,
        invoice_id: int,
        *,
        status: str,
        paid_at: date | None = None,
        note: str | None = None,
    ) -> Invoice:
        if status not in self.PAYMENT_STATUSES:
            raise ValueError("Bitte einen gültigen Zahlungsstatus auswählen.")
        normalized_note = note.strip() if note and note.strip() else None
        with self._session_factory.begin() as session:
            invoice = session.scalar(
                select(Invoice)
                .options(selectinload(Invoice.cancellation))
                .where(Invoice.id == invoice_id)
            )
            if invoice is None:
                raise LookupError("Die Rechnung wurde nicht gefunden.")
            if invoice.cancellation is not None:
                raise ValueError("Der Zahlungsstatus einer stornierten Rechnung ist gesperrt.")
            previous = {
                "payment_status": invoice.payment_status,
                "paid_at": invoice.paid_at.isoformat() if invoice.paid_at else None,
                "payment_note": invoice.payment_note,
            }
            invoice.payment_status = status
            invoice.paid_at = paid_at
            invoice.payment_note = normalized_note
            session.add(
                AuditEvent(
                    category="invoice",
                    action="payment_updated",
                    entity_type="invoice",
                    entity_id=invoice.id,
                    summary=f"Zahlungsstatus für {invoice.invoice_number} geändert",
                    changes_json=json.dumps(
                        {
                            "before": previous,
                            "after": {
                                "payment_status": status,
                                "paid_at": paid_at.isoformat() if paid_at else None,
                                "payment_note": normalized_note,
                            },
                        },
                        ensure_ascii=False,
                    ),
                    app_version=__version__,
                )
            )
            return invoice

    @staticmethod
    def _get_booking(session: Session, booking_id: int) -> Booking:
        booking = session.scalar(
            select(Booking)
            .options(selectinload(Booking.customer), selectinload(Booking.apartment))
            .where(Booking.id == booking_id)
        )
        if booking is None:
            raise LookupError("Der Vorgang wurde nicht gefunden.")
        if booking.status not in ("booked", "completed"):
            raise ValueError("Rechnungen können nur aus Buchungen erstellt werden.")
        return booking
