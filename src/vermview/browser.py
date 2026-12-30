"""Loopback-only alternative front end to the existing VermView services."""

import json
import secrets
import sqlite3
import tempfile
import threading
import webbrowser
from contextlib import closing
from datetime import date
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sqlalchemy import select

from vermview.database import create_database_engine, get_head_revision, make_session_factory
from vermview.models import Apartment, ApartmentBlock
from vermview.paths import resolve_app_paths
from vermview.services.booking_service import STATUS_TRANSITIONS, BookingData, BookingService
from vermview.services.customer_service import CustomerData, CustomerService
from vermview.services.document_integrity import DocumentIntegrityError, verify_document
from vermview.services.invoice_service import InvoiceService
from vermview.services.startup_backup import prepare_database_with_backups


class Desk:
    def __init__(self, paths):
        db = paths.database
        if not db.is_file():
            raise ValueError(f"Keine VermView-Datenbank unter {db}. Bitte zuerst VermView starten.")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as con:
            if con.execute("SELECT version_num FROM alembic_version").fetchone() != (
                get_head_revision(),
            ):
                raise ValueError(
                    "Bitte Datenbank sichern und mit der aktuellen Desktopversion öffnen."
                )
        self.factory = make_session_factory(create_database_engine(db))
        self.book = BookingService(self.factory)
        self.clients = CustomerService(self.factory)
        self.docs = paths.documents / "invoices"
        self.invoices = InvoiceService(self.factory, self.docs)

    def state(self):
        with self.factory() as session:
            rooms = [
                dict(id=a.id, code=a.code, name=a.name, max=a.max_guests)
                for a in session.scalars(select(Apartment).where(Apartment.is_active))
            ]
            blocks = [
                dict(
                    room=a.apartment_id,
                    start=a.start_date,
                    end=a.end_date,
                    label=a.category.name if a.category else "Gesperrt",
                )
                for a in session.scalars(select(ApartmentBlock))
            ]
        clients = [
            dict(id=c.id, name=c.display_name, number=c.customer_number)
            for c in self.clients.list_customers(include_archived=True)
        ]
        bills = {
            linked.id: dict(
                number=i.invoice_number,
                total=str(i.gross_amount),
                cancelled=bool(i.cancellation),
                payment=i.payment_status,
            )
            for i in self.invoices.list_invoices() for linked in i.bookings
        }
        bookings = [
            dict(
                id=b.id,
                number=b.booking_number,
                room=b.apartment_id,
                customer=b.customer_id,
                name=b.guest_name or b.customer.display_name,
                guest=b.guest_name,
                count=b.guest_count,
                start=b.arrival_date,
                end=b.departure_date,
                price=str(b.total_gross),
                source=b.source,
                notes=b.notes,
                status=b.status,
                choices=STATUS_TRANSITIONS[b.status],
                stamp=str(b.updated_at),
                bill=bills.get(b.id),
            )
            for b in self.book.list_bookings()
        ]
        return dict(rooms=rooms, blocks=blocks, clients=clients, bookings=bookings)

    def action(self, route, data):
        if route == "/state":
            return self.state()
        if route == "/client":
            fields = {
                k: data.get(k, "").strip() or None
                for k in (
                    "company_name",
                    "first_name",
                    "last_name",
                    "street",
                    "house_number",
                    "postal_code",
                    "city",
                    "email",
                )
            }
            if not (fields["company_name"] or fields["last_name"]):
                raise ValueError("Nachname oder Firma fehlt.")
            client = self.clients.create_customer(
                CustomerData(
                    customer_type="company" if fields["company_name"] else "private",
                    contact_person=None,
                    phone=None,
                    mobile=None,
                    address_extra=None,
                    country=data.get("country") or "Deutschland",
                    notes=None,
                    **fields,
                )
            )
            return dict(id=client.id, name=client.display_name, number=client.customer_number)
        key = int(data.get("id") or 0)
        if route == "/pdf":
            invoice = self.invoices.get_invoice_for_booking(key)
            if not invoice:
                raise ValueError("Keine Rechnung gefunden.")
            path = self.docs / Path(invoice.pdf_path).name
            verify_document(path, invoice.document_hash)
            return path.read_bytes()
        old = self.book.get_booking(key) if key else None
        if key and (not old or str(old.updated_at) != data.get("stamp")):
            raise ValueError("Der Vorgang wurde zwischenzeitlich geändert. Bitte neu laden.")
        if route == "/save":
            start, end = date.fromisoformat(data["start"]), date.fromisoformat(data["end"])
            nights = (end - start).days
            if nights < 1:
                raise ValueError("Bitte mindestens eine Nacht auswählen.")
            price = Decimal(data["price"])
            if data["mode"] == "night":
                price *= nights
            if (
                not price.is_finite()
                or not 0 <= price <= Decimal("999999999.99")
                or price.quantize(Decimal(".01")) != price
            ):
                raise ValueError("Bitte einen gültigen Preis in Euro und Cent eingeben.")
            entry = BookingData(
                int(data["room"]),
                int(data["customer"]),
                data["status"],
                start,
                end,
                price,
                data["guest"].strip() or None,
                int(data["count"]),
                data["notes"] or None,
                old.reservation_expires_at if old and old.status == data["status"] else None,
                data["source"],
            )
            b = self.book.update_booking(key, entry) if key else self.book.create_booking(entry)
            return dict(id=b.id)
        if route in ("/preview", "/issue") and old:
            if data["rate"] not in ("0", "7", "19"):
                raise ValueError("Steuersatz auswählen.")
            items, offer = self.invoices.default_line_items(key, tax_rate=Decimal(data["rate"]))
            if offer or sum(x.gross_amount for x in items) != old.total_gross:
                raise ValueError(
                    "Bitte das Angebot in der Desktopversion prüfen und dort abrechnen."
                )
            if route == "/preview":
                with tempfile.TemporaryDirectory() as temp:
                    return self.invoices.preview_invoice(
                        key, items, Path(temp) / "Vorschau.pdf"
                    ).read_bytes()
            invoice = self.invoices.create_invoice(key, line_items=items)
            return dict(number=invoice.invoice_number)
        raise ValueError("Unbekannte Aktion.")


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-src blob:; "
            "object-src 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        files = {
            "/": ("desk.html", "text/html; charset=utf-8"),
            "/desk.js": ("desk.js", "text/javascript; charset=utf-8"),
        }
        if self.path not in files:
            return self.send_error(404)
        name, kind = files[self.path]
        self.respond(Path(__file__).with_name(name).read_bytes(), kind)

    def do_POST(self):
        if (
            self.headers.get("Origin") != self.server.origin
            or self.headers.get("Host") != self.server.origin[7:]
            or not secrets.compare_digest(self.headers.get("X-Desk", ""), self.server.token)
        ):
            return self.send_error(403)
        code = 200
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 65536:
                raise ValueError("Ungültige Eingabegröße.")
            data = json.loads(self.rfile.read(length))
            with self.server.lock:
                result = self.server.desk.action(self.path, data)
        except (ValueError, LookupError, DocumentIntegrityError) as exc:
            code, result = 400, dict(error=str(exc))
        except Exception:
            code, result = (
                500,
                dict(error="Aktion fehlgeschlagen. Daten und Firmenprofil in VermView prüfen."),
            )
        if isinstance(result, bytes):
            return self.respond(result, "application/pdf")
        self.respond(json.dumps(result, default=str).encode(), "application/json", code)


def serve():
    paths = resolve_app_paths()
    desk = Desk(paths)
    paths.create()
    prepare_database_with_backups(paths)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.origin = f"http://127.0.0.1:{server.server_port}"
        server.token = secrets.token_urlsafe(32)
        server.lock = threading.Lock()
        server.desk = desk
        url = server.origin + "/#" + server.token
        print("Datenbank", paths.database, "\nZum Beenden Strg+C drücken.\n", url, flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve()
