from __future__ import annotations

import hashlib
import html
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from PySide6.QtGui import QPageSize, QPdfWriter, QTextDocument
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import AuditEvent, Booking, BusinessProfile, Invoice
from vermview.services.number_sequence_service import next_number


class InvoiceService:
    def __init__(self, session_factory: sessionmaker[Session], document_dir: Path) -> None:
        self._session_factory = session_factory
        self._document_dir = document_dir

    def list_invoices(self) -> list[Invoice]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Invoice)
                    .options(
                        selectinload(Invoice.booking).selectinload(Booking.customer),
                        selectinload(Invoice.booking).selectinload(Booking.apartment),
                    )
                    .order_by(Invoice.issued_at.desc(), Invoice.invoice_number.desc())
                )
            )

    def get_invoice_for_booking(self, booking_id: int) -> Invoice | None:
        with self._session_factory() as session:
            return session.scalar(select(Invoice).where(Invoice.booking_id == booking_id))

    def list_eligible_bookings(self) -> list[Booking]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(Booking)
                    .options(selectinload(Booking.customer), selectinload(Booking.apartment))
                    .outerjoin(Invoice, Invoice.booking_id == Booking.id)
                    .where(Booking.status.in_(("booked", "completed")), Invoice.id.is_(None))
                    .order_by(Booking.arrival_date, Booking.booking_number)
                )
            )

    def create_invoice(self, booking_id: int, *, tax_rate: Decimal = Decimal("0.00")) -> Invoice:
        if tax_rate not in (Decimal("0.00"), Decimal("7.00"), Decimal("19.00")):
            raise ValueError("Bitte einen gültigen Steuersatz auswählen.")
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
                if booking.status not in ("booked", "completed"):
                    raise ValueError("Rechnungen können nur aus Buchungen erstellt werden.")
                if session.scalar(select(Invoice.id).where(Invoice.booking_id == booking_id)):
                    raise ValueError("Für diesen Vorgang wurde bereits eine Rechnung ausgestellt.")
                profile = session.get(BusinessProfile, 1)
                if profile is None:
                    raise ValueError("Bitte zuerst die eigenen Stammdaten vollständig speichern.")
                if not (profile.company_name or profile.first_name or profile.last_name):
                    raise ValueError("In den Stammdaten fehlt der Name des Rechnungsausstellers.")
                if not (profile.street and profile.postal_code and profile.city):
                    raise ValueError("In den Stammdaten fehlt die vollständige Absenderanschrift.")

                issued_at = datetime.now(UTC)
                invoice_number = next_number(
                    session,
                    sequence_name=f"invoice-{issued_at.year}",
                    prefix=f"R-{issued_at.year}",
                    width=4,
                )
                customer = self._customer_snapshot(booking)
                issuer = self._issuer_snapshot(profile)
                divisor = Decimal("1.00") + tax_rate / Decimal("100.00")
                net_amount = (booking.total_gross / divisor).quantize(Decimal("0.01"))
                tax_amount = booking.total_gross - net_amount
                line_items = [
                    {
                        "description": (
                            f"Unterkunft {booking.apartment.code} – {booking.apartment.name}"
                        ),
                        "quantity": booking.billable_nights,
                        "unit": "Nächte",
                        "net_amount": str(net_amount),
                        "tax_rate": str(tax_rate),
                        "tax_amount": str(tax_amount),
                        "gross_amount": str(booking.total_gross),
                    }
                ]
                invoice = Invoice(
                    invoice_number=invoice_number,
                    booking_id=booking.id,
                    issued_at=issued_at,
                    service_start=booking.arrival_date,
                    service_end=booking.departure_date,
                    net_amount=net_amount,
                    tax_rate=tax_rate,
                    tax_amount=tax_amount,
                    gross_amount=booking.total_gross,
                    customer_snapshot=json.dumps(customer, ensure_ascii=False),
                    issuer_snapshot=json.dumps(issuer, ensure_ascii=False),
                    line_items_snapshot=json.dumps(line_items, ensure_ascii=False),
                    pdf_path="",
                    document_hash="",
                )
                session.add(invoice)
                session.flush()
                self._document_dir.mkdir(parents=True, exist_ok=True)
                created_path = self._document_dir / f"{invoice_number}.pdf"
                self._write_pdf(
                    created_path, invoice, booking, customer, issuer, profile.invoice_footer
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
                            {"booking_id": booking.id, "gross_amount": str(booking.total_gross)}
                        ),
                        app_version=__version__,
                    )
                )
                return invoice
        except Exception:
            if created_path is not None and created_path.exists():
                created_path.unlink()
            raise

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

    @staticmethod
    def _write_pdf(
        path: Path,
        invoice: Invoice,
        booking: Booking,
        customer: dict[str, str | None],
        issuer: dict[str, str | None],
        footer: str | None,
    ) -> None:
        def line(*parts: str | None) -> str:
            return " ".join(html.escape(part) for part in parts if part)

        issuer_name = issuer.get("company_name") or line(
            issuer.get("first_name"), issuer.get("last_name")
        )
        customer_address = line(customer.get("street"), customer.get("house_number"))
        customer_city = line(customer.get("postal_code"), customer.get("city"))
        amount = f"{invoice.gross_amount:.2f} €".replace(".", ",")
        net_amount = f"{invoice.net_amount:.2f} €".replace(".", ",")
        tax_amount = f"{invoice.tax_amount:.2f} €".replace(".", ",")
        tax_rate = f"{invoice.tax_rate:.2f} %".replace(".", ",")
        content = f"""
        <html><body style="font-family: Segoe UI, sans-serif; font-size: 10pt;">
        <h2>{issuer_name}</h2>
        <p>{line(issuer.get("street"), issuer.get("house_number"))}<br>
        {line(issuer.get("postal_code"), issuer.get("city"))}</p>
        <br><p><b>{html.escape(customer.get("name") or "")}</b><br>
        {customer_address}<br>{customer_city}</p>
        <h1>Rechnung {html.escape(invoice.invoice_number)}</h1>
        <p>Rechnungsdatum: {invoice.issued_at:%d.%m.%Y}<br>
        Vorgang: {html.escape(booking.booking_number)}<br>
        Leistungszeitraum: {invoice.service_start:%d.%m.%Y} – {invoice.service_end:%d.%m.%Y}</p>
        <table width="100%" cellspacing="0" cellpadding="8" border="1">
        <tr><th align="left">Leistung</th><th>Umfang</th><th align="right">Betrag</th></tr>
        <tr><td>{html.escape(booking.apartment.code)} – {html.escape(booking.apartment.name)}</td>
        <td align="center">{booking.billable_nights} Nächte</td>
        <td align="right">{amount}</td></tr></table>
        <p align="right">Netto: {net_amount}<br>
        Umsatzsteuer {tax_rate}: {tax_amount}</p>
        <h2 align="right">Gesamt: {amount}</h2>
        <p>{html.escape(footer or "")}</p>
        <hr><p>Bank: {html.escape(issuer.get("bank_name") or "")} ·
        IBAN: {html.escape(issuer.get("iban") or "")} ·
        BIC: {html.escape(issuer.get("bic") or "")}</p>
        </body></html>
        """
        writer = QPdfWriter(str(path))
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setTitle(f"Rechnung {invoice.invoice_number}")
        document = QTextDocument()
        document.setHtml(content)
        document.print_(writer)
