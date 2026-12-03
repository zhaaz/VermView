from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import AuditEvent, Booking, BusinessProfile, Offer
from vermview.services.document_items import (
    DocumentLineItem,
    snapshot_json,
    totals,
    validate_line_items,
)
from vermview.services.document_pdf import render_document_pdf
from vermview.services.number_sequence_service import next_number


class OfferService:
    def __init__(self, session_factory: sessionmaker[Session], document_dir: Path) -> None:
        self._session_factory = session_factory
        self._document_dir = document_dir

    @property
    def preview_dir(self) -> Path:
        return self._document_dir.parent / "previews"

    def list_offers(self, booking_id: int) -> list[Offer]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Offer)
                    .where(Offer.booking_id == booking_id)
                    .order_by(Offer.issued_at.desc(), Offer.offer_number.desc())
                )
            )

    def default_line_items(self, booking_id: int) -> list[DocumentLineItem]:
        with self._session_factory() as session:
            booking = self._get_booking(session, booking_id)
            quantity = Decimal(booking.billable_nights)
            return [
                DocumentLineItem(
                    description=f"Unterkunft {booking.apartment.code} - {booking.apartment.name}",
                    quantity=quantity,
                    unit="Nächte",
                    unit_gross=booking.total_gross / quantity,
                    tax_rate=Decimal("7.00"),
                )
            ]

    def preview_offer(
        self, booking_id: int, line_items: list[DocumentLineItem], path: Path
    ) -> Path:
        items = validate_line_items(line_items)
        with self._session_factory() as session:
            booking = self._get_booking(session, booking_id)
            profile = session.get(BusinessProfile, 1)
            self._validate_profile(profile)
            render_document_pdf(
                path,
                kind="Angebot",
                number=None,
                issued_at=datetime.now(UTC),
                service_start=booking.arrival_date,
                service_end=booking.departure_date,
                booking_number=booking.booking_number,
                customer=self._customer_snapshot(booking),
                issuer=self._issuer_snapshot(profile),
                items=items,
                footer=profile.invoice_footer,
                preview=True,
            )
        return path

    def create_offer(
        self, booking_id: int, *, line_items: list[DocumentLineItem] | None = None
    ) -> Offer:
        items = validate_line_items(
            self.default_line_items(booking_id) if line_items is None else line_items
        )
        created_path: Path | None = None
        try:
            with self._session_factory.begin() as session:
                booking = self._get_booking(session, booking_id)
                profile = session.get(BusinessProfile, 1)
                self._validate_profile(profile)
                issued_at = datetime.now(UTC)
                offer_number = next_number(
                    session,
                    sequence_name=f"offer-{issued_at.year}",
                    prefix=f"A-{issued_at.year}",
                    width=4,
                )
                customer = self._customer_snapshot(booking)
                issuer = self._issuer_snapshot(profile)
                _net, _tax, gross = totals(items)
                offer = Offer(
                    offer_number=offer_number,
                    booking_id=booking.id,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    gross_amount=gross,
                    customer_snapshot=json.dumps(customer, ensure_ascii=False),
                    issuer_snapshot=json.dumps(issuer, ensure_ascii=False),
                    line_items_snapshot=snapshot_json(items),
                    pdf_path="",
                    document_hash="",
                )
                session.add(offer)
                session.flush()
                created_path = self._document_dir / f"{offer_number}.pdf"
                render_document_pdf(
                    created_path,
                    kind="Angebot",
                    number=offer_number,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    booking_number=booking.booking_number,
                    customer=customer,
                    issuer=issuer,
                    items=items,
                    footer=profile.invoice_footer,
                )
                offer.pdf_path = str(created_path)
                offer.document_hash = hashlib.sha256(created_path.read_bytes()).hexdigest()
                session.add(
                    AuditEvent(
                        category="offer",
                        action="created",
                        entity_type="offer",
                        entity_id=offer.id,
                        summary=f"Angebot {offer_number} erstellt",
                        changes_json=json.dumps(
                            {"booking_id": booking.id, "gross_amount": str(gross)}
                        ),
                        app_version=__version__,
                    )
                )
                return offer
        except Exception:
            if created_path is not None and created_path.exists():
                created_path.unlink()
            raise

    @staticmethod
    def _get_booking(session: Session, booking_id: int) -> Booking:
        booking = session.scalar(
            select(Booking)
            .options(selectinload(Booking.customer), selectinload(Booking.apartment))
            .where(Booking.id == booking_id)
        )
        if booking is None:
            raise LookupError("Der Vorgang wurde nicht gefunden.")
        if booking.status not in ("offer", "reserved", "booked"):
            raise ValueError(
                "Angebote können nur aus Anfragen, Reservierungen oder Buchungen erstellt werden."
            )
        return booking

    @staticmethod
    def _validate_profile(profile: BusinessProfile | None) -> None:
        if profile is None:
            raise ValueError("Bitte zuerst die eigenen Stammdaten vollständig speichern.")
        if not (profile.company_name or profile.first_name or profile.last_name):
            raise ValueError("In den Stammdaten fehlt der Name des Absenders.")
        if not (profile.street and profile.postal_code and profile.city):
            raise ValueError("In den Stammdaten fehlt die vollständige Absenderanschrift.")

    @staticmethod
    def _customer_snapshot(booking: Booking) -> dict[str, str | None]:
        customer = booking.customer
        return {
            "customer_number": customer.customer_number,
            "name": customer.display_name,
            "contact_person": customer.contact_person,
            "street": customer.street,
            "house_number": customer.house_number,
            "address_extra": customer.address_extra,
            "postal_code": customer.postal_code,
            "city": customer.city,
            "country": customer.country,
        }

    @staticmethod
    def _issuer_snapshot(profile: BusinessProfile) -> dict[str, str | None]:
        return {
            field: getattr(profile, field)
            for field in (
                "company_name",
                "first_name",
                "last_name",
                "street",
                "house_number",
                "address_extra",
                "postal_code",
                "city",
                "country",
                "email",
                "phone",
                "tax_number",
                "vat_id",
                "bank_name",
                "iban",
                "bic",
            )
        }
