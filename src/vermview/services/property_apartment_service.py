from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import Apartment, ApartmentBlock, AuditEvent, Booking, Owner, Property


@dataclass(frozen=True, slots=True)
class PropertyData:
    code: str
    name: str
    street: str
    house_number: str
    address_extra: str | None
    postal_code: str
    city: str
    country: str
    guest_information: str | None
    notes: str | None


@dataclass(frozen=True, slots=True)
class ApartmentData:
    code: str
    name: str
    owner_id: int
    property_id: int
    color: str
    description: str | None
    size_sqm: float | None
    equipment: str | None
    notes: str | None


class PropertyService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_properties(self, *, include_archived: bool = False) -> list[Property]:
        with self._session_factory() as session:
            statement = select(Property)
            if not include_archived:
                statement = statement.where(Property.is_active.is_(True))
            return list(session.scalars(statement.order_by(Property.name, Property.code)))

    def get_property(self, property_id: int) -> Property | None:
        with self._session_factory() as session:
            return session.get(Property, property_id)

    def create_property(self, data: PropertyData) -> Property:
        with self._session_factory.begin() as session:
            self._ensure_unique_code(session, data.code)
            property_item = Property(**asdict(data))
            session.add(property_item)
            session.flush()
            _add_audit(
                session,
                category="property",
                action="created",
                entity_id=property_item.id,
                summary=f"Objekt {property_item.code} angelegt",
                changes=asdict(data),
            )
            return property_item

    def update_property(self, property_id: int, data: PropertyData) -> Property:
        with self._session_factory.begin() as session:
            property_item = session.get(Property, property_id)
            if property_item is None:
                raise LookupError("Das Objekt wurde nicht gefunden.")
            self._ensure_unique_code(session, data.code, exclude_id=property_id)
            before = {field: getattr(property_item, field) for field in asdict(data)}
            for field, value in asdict(data).items():
                setattr(property_item, field, value)
            changes = _changes(before, asdict(data))
            if changes:
                _add_audit(
                    session,
                    category="property",
                    action="updated",
                    entity_id=property_item.id,
                    summary=f"Objekt {property_item.code} geändert",
                    changes=changes,
                )
            return property_item

    def archive_property(self, property_id: int) -> None:
        with self._session_factory.begin() as session:
            property_item = session.get(Property, property_id)
            if property_item is None:
                raise LookupError("Das Objekt wurde nicht gefunden.")
            if not property_item.is_active:
                return
            assigned_apartment = session.scalar(
                select(Apartment.id)
                .where(Apartment.property_id == property_id, Apartment.is_active.is_(True))
                .limit(1)
            )
            if assigned_apartment is not None:
                raise ValueError(
                    "Das Objekt enthält noch aktive Apartments und kann nicht archiviert werden."
                )
            property_item.is_active = False
            _add_audit(
                session,
                category="property",
                action="archived",
                entity_id=property_item.id,
                summary=f"Objekt {property_item.code} archiviert",
                changes={"is_active": {"old": True, "new": False}},
            )

    def reactivate_property(self, property_id: int) -> None:
        with self._session_factory.begin() as session:
            property_item = session.get(Property, property_id)
            if property_item is None:
                raise LookupError("Das Objekt wurde nicht gefunden.")
            if property_item.is_active:
                return
            property_item.is_active = True
            _add_audit(
                session,
                category="property",
                action="reactivated",
                entity_id=property_item.id,
                summary=f"Objekt {property_item.code} reaktiviert",
                changes={"is_active": {"old": False, "new": True}},
            )

    def delete_property(self, property_id: int) -> None:
        with self._session_factory.begin() as session:
            property_item = session.get(Property, property_id)
            if property_item is None:
                raise LookupError("Das Objekt wurde nicht gefunden.")
            assigned_apartment = session.scalar(
                select(Apartment.id).where(Apartment.property_id == property_id).limit(1)
            )
            if assigned_apartment is not None:
                raise ValueError(
                    "Das Objekt enthält noch Apartments und kann nicht gelöscht werden. "
                    "Archivierte Apartments müssen ebenfalls berücksichtigt werden."
                )
            code = property_item.code
            name = property_item.name
            session.delete(property_item)
            _add_audit(
                session,
                category="property",
                action="deleted",
                entity_id=property_id,
                summary=f"Objekt {code} endgültig gelöscht",
                changes={"code": code, "name": name},
            )

    @staticmethod
    def _ensure_unique_code(
        session: Session, code: str, *, exclude_id: int | None = None
    ) -> None:
        statement = select(Property.id).where(Property.code == code)
        if exclude_id is not None:
            statement = statement.where(Property.id != exclude_id)
        if session.scalar(statement.limit(1)) is not None:
            raise ValueError("Der Objekt-Code ist bereits vergeben.")


class ApartmentService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_apartments(self, *, include_archived: bool = False) -> list[Apartment]:
        with self._session_factory() as session:
            statement = select(Apartment).options(
                selectinload(Apartment.owner), selectinload(Apartment.property)
            )
            if not include_archived:
                statement = statement.where(Apartment.is_active.is_(True))
            statement = statement.order_by(Apartment.code, Apartment.name)
            return list(session.scalars(statement))

    def get_apartment(self, apartment_id: int) -> Apartment | None:
        with self._session_factory() as session:
            return session.scalar(
                select(Apartment)
                .options(selectinload(Apartment.owner), selectinload(Apartment.property))
                .where(Apartment.id == apartment_id)
            )

    def create_apartment(self, data: ApartmentData) -> Apartment:
        with self._session_factory.begin() as session:
            self._validate_assignments(session, data)
            self._ensure_unique_code(session, data.code)
            apartment = Apartment(**asdict(data))
            session.add(apartment)
            session.flush()
            _add_audit(
                session,
                category="apartment",
                action="created",
                entity_id=apartment.id,
                summary=f"Apartment {apartment.code} angelegt",
                changes=asdict(data),
            )
            return apartment

    def update_apartment(self, apartment_id: int, data: ApartmentData) -> Apartment:
        with self._session_factory.begin() as session:
            apartment = session.get(Apartment, apartment_id)
            if apartment is None:
                raise LookupError("Das Apartment wurde nicht gefunden.")
            self._validate_assignments(session, data)
            self._ensure_unique_code(session, data.code, exclude_id=apartment_id)
            before = {field: getattr(apartment, field) for field in asdict(data)}
            for field, value in asdict(data).items():
                setattr(apartment, field, value)
            changes = _changes(before, asdict(data))
            if changes:
                _add_audit(
                    session,
                    category="apartment",
                    action="updated",
                    entity_id=apartment.id,
                    summary=f"Apartment {apartment.code} geändert",
                    changes=changes,
                )
            return apartment

    def archive_apartment(self, apartment_id: int) -> None:
        with self._session_factory.begin() as session:
            apartment = session.get(Apartment, apartment_id)
            if apartment is None:
                raise LookupError("Das Apartment wurde nicht gefunden.")
            if not apartment.is_active:
                return
            apartment.is_active = False
            _add_audit(
                session,
                category="apartment",
                action="archived",
                entity_id=apartment.id,
                summary=f"Apartment {apartment.code} archiviert",
                changes={"is_active": {"old": True, "new": False}},
            )

    def reactivate_apartment(self, apartment_id: int) -> None:
        with self._session_factory.begin() as session:
            apartment = session.get(Apartment, apartment_id)
            if apartment is None:
                raise LookupError("Das Apartment wurde nicht gefunden.")
            if apartment.is_active:
                return
            owner = session.get(Owner, apartment.owner_id)
            if owner is None or not owner.is_active:
                raise ValueError(
                    "Der zugeordnete Eigentümer muss vor dem Apartment reaktiviert werden."
                )
            property_item = session.get(Property, apartment.property_id)
            if property_item is None or not property_item.is_active:
                raise ValueError(
                    "Das zugeordnete Objekt muss vor dem Apartment reaktiviert werden."
                )
            apartment.is_active = True
            _add_audit(
                session,
                category="apartment",
                action="reactivated",
                entity_id=apartment.id,
                summary=f"Apartment {apartment.code} reaktiviert",
                changes={"is_active": {"old": False, "new": True}},
            )

    def delete_apartment(self, apartment_id: int) -> None:
        with self._session_factory.begin() as session:
            apartment = session.get(Apartment, apartment_id)
            if apartment is None:
                raise LookupError("Das Apartment wurde nicht gefunden.")
            assigned_booking = session.scalar(
                select(Booking.id).where(Booking.apartment_id == apartment_id).limit(1)
            )
            assigned_block = session.scalar(
                select(ApartmentBlock.id)
                .where(ApartmentBlock.apartment_id == apartment_id)
                .limit(1)
            )
            if assigned_booking is not None or assigned_block is not None:
                raise ValueError(
                    "Das Apartment wird bereits in einem Vorgang oder einer Sperrzeit verwendet "
                    "und kann nicht gelöscht werden. Bitte das Apartment stattdessen archivieren."
                )
            code = apartment.code
            name = apartment.name
            session.delete(apartment)
            _add_audit(
                session,
                category="apartment",
                action="deleted",
                entity_id=apartment_id,
                summary=f"Apartment {code} endgültig gelöscht",
                changes={"code": code, "name": name},
            )

    @staticmethod
    def _validate_assignments(session: Session, data: ApartmentData) -> None:
        owner = session.get(Owner, data.owner_id)
        if owner is None or not owner.is_active:
            raise ValueError("Bitte einen aktiven Eigentümer auswählen.")
        property_item = session.get(Property, data.property_id)
        if property_item is None or not property_item.is_active:
            raise ValueError("Bitte ein aktives Objekt auswählen.")

    @staticmethod
    def _ensure_unique_code(
        session: Session, code: str, *, exclude_id: int | None = None
    ) -> None:
        statement = select(Apartment.id).where(Apartment.code == code)
        if exclude_id is not None:
            statement = statement.where(Apartment.id != exclude_id)
        if session.scalar(statement.limit(1)) is not None:
            raise ValueError("Der Apartment-Code ist bereits vergeben.")


def _changes(before: dict, after: dict) -> dict:
    return {
        field: {"old": before[field], "new": value}
        for field, value in after.items()
        if before[field] != value
    }


def _add_audit(
    session: Session,
    *,
    category: str,
    action: str,
    entity_id: int,
    summary: str,
    changes: dict,
) -> None:
    session.add(
        AuditEvent(
            category=category,
            action=action,
            entity_type=category,
            entity_id=entity_id,
            summary=summary,
            changes_json=json.dumps(changes, ensure_ascii=False, default=str),
            app_version=__version__,
        )
    )
