from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.models import Apartment, AuditEvent, Owner
from vermview.services.property_apartment_service import UNASSIGNED_OWNER_NUMBER


@dataclass(frozen=True, slots=True)
class OwnerData:
    owner_type: str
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


class OwnerService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_owners(self, *, include_archived: bool = False) -> list[Owner]:
        with self._session_factory() as session:
            statement = select(Owner).where(Owner.owner_number != UNASSIGNED_OWNER_NUMBER)
            if not include_archived:
                statement = statement.where(Owner.is_active.is_(True))
            statement = statement.order_by(Owner.last_name, Owner.company_name, Owner.owner_number)
            return list(session.scalars(statement))

    def get_owner(self, owner_id: int) -> Owner | None:
        with self._session_factory() as session:
            return session.get(Owner, owner_id)

    def create_owner(self, data: OwnerData) -> Owner:
        with self._session_factory.begin() as session:
            owner = Owner(owner_number=self._next_owner_number(session), **asdict(data))
            session.add(owner)
            session.flush()
            self._add_audit(
                session,
                action="created",
                owner=owner,
                summary=f"Eigentümer {owner.owner_number} angelegt",
                changes=asdict(data),
            )
            return owner

    def update_owner(self, owner_id: int, data: OwnerData) -> Owner:
        with self._session_factory.begin() as session:
            owner = session.get(Owner, owner_id)
            if owner is None:
                raise LookupError("Der Eigentümer wurde nicht gefunden.")

            before = {field: getattr(owner, field) for field in asdict(data)}
            for field, value in asdict(data).items():
                setattr(owner, field, value)
            changes = {
                field: {"old": before[field], "new": value}
                for field, value in asdict(data).items()
                if before[field] != value
            }
            if changes:
                self._add_audit(
                    session,
                    action="updated",
                    owner=owner,
                    summary=f"Eigentümer {owner.owner_number} geändert",
                    changes=changes,
                )
            return owner

    def archive_owner(self, owner_id: int) -> None:
        with self._session_factory.begin() as session:
            owner = session.get(Owner, owner_id)
            if owner is None:
                raise LookupError("Der Eigentümer wurde nicht gefunden.")
            if not owner.is_active:
                return
            assigned_apartment = session.scalar(
                select(Apartment.id)
                .where(Apartment.owner_id == owner_id, Apartment.is_active.is_(True))
                .limit(1)
            )
            if assigned_apartment is not None:
                raise ValueError(
                    "Der Eigentümer ist noch einem aktiven Apartment zugeordnet und kann nicht "
                    "archiviert werden."
                )
            owner.is_active = False
            self._add_audit(
                session,
                action="archived",
                owner=owner,
                summary=f"Eigentümer {owner.owner_number} archiviert",
                changes={"is_active": {"old": True, "new": False}},
            )

    def reactivate_owner(self, owner_id: int) -> None:
        with self._session_factory.begin() as session:
            owner = session.get(Owner, owner_id)
            if owner is None:
                raise LookupError("Der Eigentümer wurde nicht gefunden.")
            if owner.is_active:
                return
            owner.is_active = True
            self._add_audit(
                session,
                action="reactivated",
                owner=owner,
                summary=f"Eigentümer {owner.owner_number} reaktiviert",
                changes={"is_active": {"old": False, "new": True}},
            )

    def delete_owner(self, owner_id: int) -> None:
        with self._session_factory.begin() as session:
            owner = session.get(Owner, owner_id)
            if owner is None:
                raise LookupError("Der Eigentümer wurde nicht gefunden.")
            assigned_apartment = session.scalar(
                select(Apartment.id).where(Apartment.owner_id == owner_id).limit(1)
            )
            if assigned_apartment is not None:
                raise ValueError(
                    "Der Eigentümer ist noch einem Apartment zugeordnet und kann nicht gelöscht "
                    "werden. Archivierte Apartments müssen ebenfalls berücksichtigt werden."
                )
            owner_number = owner.owner_number
            owner_name = owner.display_name
            session.delete(owner)
            session.add(
                AuditEvent(
                    category="owner",
                    action="deleted",
                    entity_type="owner",
                    entity_id=owner_id,
                    summary=f"Eigentümer {owner_number} endgültig gelöscht",
                    changes_json=json.dumps(
                        {"owner_number": owner_number, "display_name": owner_name},
                        ensure_ascii=False,
                    ),
                    app_version=__version__,
                )
            )

    @staticmethod
    def _next_owner_number(session: Session) -> str:
        numbers = session.scalars(select(Owner.owner_number)).all()
        highest = 0
        for number in numbers:
            if number.startswith("E-") and number[2:].isdigit():
                highest = max(highest, int(number[2:]))
        return f"E-{highest + 1:04d}"

    @staticmethod
    def _add_audit(
        session: Session,
        *,
        action: str,
        owner: Owner,
        summary: str,
        changes: dict,
    ) -> None:
        session.add(
            AuditEvent(
                category="owner",
                action=action,
                entity_type="owner",
                entity_id=owner.id,
                summary=summary,
                changes_json=json.dumps(changes, ensure_ascii=False, default=str),
                app_version=__version__,
            )
        )
