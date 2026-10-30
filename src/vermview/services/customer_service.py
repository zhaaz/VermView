from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.models import AuditEvent, Booking, Customer


@dataclass(frozen=True, slots=True)
class CustomerData:
    customer_type: str
    company_name: str | None
    first_name: str | None
    last_name: str | None
    contact_person: str | None
    email: str | None
    phone: str | None
    mobile: str | None
    street: str | None
    house_number: str | None
    address_extra: str | None
    postal_code: str | None
    city: str | None
    country: str
    notes: str | None


class CustomerService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_customers(self, *, include_archived: bool = False) -> list[Customer]:
        with self._session_factory() as session:
            statement = select(Customer)
            if not include_archived:
                statement = statement.where(Customer.is_active.is_(True))
            statement = statement.order_by(
                Customer.last_name, Customer.company_name, Customer.customer_number
            )
            return list(session.scalars(statement))

    def get_customer(self, customer_id: int) -> Customer | None:
        with self._session_factory() as session:
            return session.get(Customer, customer_id)

    def create_customer(self, data: CustomerData) -> Customer:
        with self._session_factory.begin() as session:
            customer = Customer(customer_number=self._next_customer_number(session), **asdict(data))
            session.add(customer)
            session.flush()
            self._add_audit(
                session,
                action="created",
                customer=customer,
                summary=f"Kunde {customer.customer_number} angelegt",
                changes=asdict(data),
            )
            return customer

    def update_customer(self, customer_id: int, data: CustomerData) -> Customer:
        with self._session_factory.begin() as session:
            customer = session.get(Customer, customer_id)
            if customer is None:
                raise LookupError("Der Kunde wurde nicht gefunden.")

            before = {field: getattr(customer, field) for field in asdict(data)}
            for field, value in asdict(data).items():
                setattr(customer, field, value)
            changes = {
                field: {"old": before[field], "new": value}
                for field, value in asdict(data).items()
                if before[field] != value
            }
            if changes:
                self._add_audit(
                    session,
                    action="updated",
                    customer=customer,
                    summary=f"Kunde {customer.customer_number} geändert",
                    changes=changes,
                )
            return customer

    def archive_customer(self, customer_id: int) -> None:
        with self._session_factory.begin() as session:
            customer = session.get(Customer, customer_id)
            if customer is None:
                raise LookupError("Der Kunde wurde nicht gefunden.")
            if not customer.is_active:
                return
            customer.is_active = False
            self._add_audit(
                session,
                action="archived",
                customer=customer,
                summary=f"Kunde {customer.customer_number} archiviert",
                changes={"is_active": {"old": True, "new": False}},
            )

    def reactivate_customer(self, customer_id: int) -> None:
        with self._session_factory.begin() as session:
            customer = session.get(Customer, customer_id)
            if customer is None:
                raise LookupError("Der Kunde wurde nicht gefunden.")
            if customer.is_active:
                return
            customer.is_active = True
            self._add_audit(
                session,
                action="reactivated",
                customer=customer,
                summary=f"Kunde {customer.customer_number} reaktiviert",
                changes={"is_active": {"old": False, "new": True}},
            )

    def delete_customer(self, customer_id: int) -> None:
        with self._session_factory.begin() as session:
            customer = session.get(Customer, customer_id)
            if customer is None:
                raise LookupError("Der Kunde wurde nicht gefunden.")
            assigned_booking = session.scalar(
                select(Booking.id).where(Booking.customer_id == customer_id).limit(1)
            )
            if assigned_booking is not None:
                raise ValueError(
                    "Der Kunde wird bereits in einem Vorgang verwendet und kann nicht gelöscht "
                    "werden. Bitte den Kunden stattdessen archivieren."
                )
            customer_number = customer.customer_number
            customer_name = customer.display_name
            session.delete(customer)
            session.add(
                AuditEvent(
                    category="customer",
                    action="deleted",
                    entity_type="customer",
                    entity_id=customer_id,
                    summary=f"Kunde {customer_number} endgültig gelöscht",
                    changes_json=json.dumps(
                        {
                            "customer_number": customer_number,
                            "display_name": customer_name,
                        },
                        ensure_ascii=False,
                    ),
                    app_version=__version__,
                )
            )

    @staticmethod
    def _next_customer_number(session: Session) -> str:
        numbers = session.scalars(select(Customer.customer_number)).all()
        highest = 0
        for number in numbers:
            if number.startswith("K-") and number[2:].isdigit():
                highest = max(highest, int(number[2:]))
        return f"K-{highest + 1:04d}"

    @staticmethod
    def _add_audit(
        session: Session,
        *,
        action: str,
        customer: Customer,
        summary: str,
        changes: dict,
    ) -> None:
        session.add(
            AuditEvent(
                category="customer",
                action=action,
                entity_type="customer",
                entity_id=customer.id,
                summary=summary,
                changes_json=json.dumps(changes, ensure_ascii=False, default=str),
                app_version=__version__,
            )
        )
