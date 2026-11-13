from __future__ import annotations

import hashlib
import html
import json
from datetime import UTC, datetime
from pathlib import Path

from PySide6.QtGui import QPageSize, QPdfWriter, QTextDocument
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import AuditEvent, Booking, BusinessProfile, Offer
from vermview.services.number_sequence_service import next_number


class OfferService:
    def __init__(self, session_factory: sessionmaker[Session], document_dir: Path) -> None:
        self._session_factory = session_factory
        self._document_dir = document_dir

    def list_offers(self, booking_id: int) -> list[Offer]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Offer)
                    .where(Offer.booking_id == booking_id)
                    .order_by(Offer.issued_at.desc(), Offer.offer_number.desc())
                )
            )

    def create_offer(self, booking_id: int) -> Offer:
        created_path: Path | None = None
        try:
            with self._session_factory.begin() as session:
                booking = session.scalar(
                    select(Booking)
                    .options(selectinload(Booking.customer), selectinload(Booking.apartment))
                    .where(Booking.id == booking_id)
                )
                if booking is None:
                    raise LookupError("Der Vorgang wurde nicht gefunden.")
                if booking.status not in ("offer", "reserved", "booked"):
                    raise ValueError(
                        "Angebote können nur aus Angeboten, Reservierungen oder Buchungen "
                        "erstellt werden."
                    )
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
                line_items = [
                    {
                        "description": (
                            f"Unterkunft {booking.apartment.code} – {booking.apartment.name}"
                        ),
                        "quantity": booking.billable_nights,
                        "unit": "Nächte",
                        "gross_amount": str(booking.total_gross),
                    }
                ]
                offer = Offer(
                    offer_number=offer_number,
                    booking_id=booking.id,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    gross_amount=booking.total_gross,
                    customer_snapshot=json.dumps(customer, ensure_ascii=False),
                    issuer_snapshot=json.dumps(issuer, ensure_ascii=False),
                    line_items_snapshot=json.dumps(line_items, ensure_ascii=False),
                    pdf_path="",
                    document_hash="",
                )
                session.add(offer)
                session.flush()
                self._document_dir.mkdir(parents=True, exist_ok=True)
                created_path = self._document_dir / f"{offer_number}.pdf"
                self._write_pdf(created_path, offer, booking, customer, issuer)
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
                            {"booking_id": booking.id, "gross_amount": str(booking.total_gross)}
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
            )
        }

    @staticmethod
    def _write_pdf(
        path: Path,
        offer: Offer,
        booking: Booking,
        customer: dict[str, str | None],
        issuer: dict[str, str | None],
    ) -> None:
        def line(*parts: str | None) -> str:
            return " ".join(html.escape(part) for part in parts if part)

        issuer_name = issuer.get("company_name") or line(
            issuer.get("first_name"), issuer.get("last_name")
        )
        amount = f"{offer.gross_amount:.2f} €".replace(".", ",")
        content = f"""
        <html><body style="font-family: Segoe UI, sans-serif; font-size: 10pt;">
        <h2>{issuer_name}</h2>
        <p>{line(issuer.get("street"), issuer.get("house_number"))}<br>
        {line(issuer.get("postal_code"), issuer.get("city"))}</p>
        <br><p><b>{html.escape(customer.get("name") or "")}</b><br>
        {line(customer.get("street"), customer.get("house_number"))}<br>
        {line(customer.get("postal_code"), customer.get("city"))}</p>
        <h1>Angebot {html.escape(offer.offer_number)}</h1>
        <p>Erstellt am: {offer.issued_at:%d.%m.%Y}<br>
        Vorgang: {html.escape(booking.booking_number)}<br>
        Zeitraum: {offer.service_start:%d.%m.%Y} – {offer.service_end:%d.%m.%Y}</p>
        <table width="100%" cellspacing="0" cellpadding="8" border="1">
        <tr><th align="left">Leistung</th><th>Umfang</th><th align="right">Betrag</th></tr>
        <tr><td>{html.escape(booking.apartment.code)} – 
        {html.escape(booking.apartment.name)}</td>
        <td align="center">{booking.billable_nights} Nächte</td>
        <td align="right">{amount}</td></tr></table>
        <h2 align="right">Gesamtpreis: {amount}</h2>
        <p>Dieses Angebot wurde auf Grundlage des Vorgangs 
        {html.escape(booking.booking_number)} erstellt.</p>
        </body></html>
        """
        writer = QPdfWriter(str(path))
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setTitle(f"Angebot {offer.offer_number}")
        document = QTextDocument()
        document.setHtml(content)
        document.print_(writer)
