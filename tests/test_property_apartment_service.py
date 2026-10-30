import pytest
from sqlalchemy import func, select

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import AuditEvent
from vermview.services.owner_service import OwnerData, OwnerService
from vermview.services.property_apartment_service import (
    ApartmentData,
    ApartmentService,
    PropertyData,
    PropertyService,
    is_unassigned_owner,
    is_unassigned_property,
)


def owner_data(last_name: str) -> OwnerData:
    return OwnerData(
        owner_type="private",
        company_name=None,
        first_name="Max",
        last_name=last_name,
        contact_person=None,
        email=None,
        phone=None,
        mobile=None,
        street=None,
        house_number=None,
        address_extra=None,
        postal_code=None,
        city=None,
        country="Deutschland",
        notes=None,
    )


def property_data() -> PropertyData:
    return PropertyData(
        code="HAUS-NORD",
        name="Haus Nord",
        street="Musterstraße",
        house_number="1",
        address_extra=None,
        postal_code="12345",
        city="Musterstadt",
        country="Deutschland",
        guest_information="Check-in ab 15 Uhr",
        notes=None,
    )


def apartment_data(owner_id: int | None, property_id: int | None) -> ApartmentData:
    return ApartmentData(
        code="A-01",
        name="Apartment 1",
        owner_id=owner_id,
        property_id=property_id,
        color="#4F6BED",
        description="Apartment im Erdgeschoss",
        size_sqm=42.5,
        max_guests=3,
        equipment="Küche, WLAN",
        notes=None,
    )


def test_property_apartment_assignments_and_archiving_rules(tmp_path) -> None:
    database_path = tmp_path / "catalog.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    owner_service = OwnerService(session_factory)
    property_service = PropertyService(session_factory)
    apartment_service = ApartmentService(session_factory)

    first_owner = owner_service.create_owner(owner_data("Mustermann"))
    second_owner = owner_service.create_owner(owner_data("Musterfrau"))
    property_item = property_service.create_property(property_data())
    apartment = apartment_service.create_apartment(apartment_data(first_owner.id, property_item.id))

    stored = apartment_service.list_apartments()[0]
    assert stored.owner.display_name == "Max Mustermann"
    assert stored.property.name == "Haus Nord"
    assert stored.max_guests == 3

    apartment_service.update_apartment(
        apartment.id, apartment_data(second_owner.id, property_item.id)
    )
    assert apartment_service.get_apartment(apartment.id).owner_id == second_owner.id

    with pytest.raises(ValueError, match="aktiven Apartment"):
        owner_service.archive_owner(second_owner.id)
    with pytest.raises(ValueError, match="aktive Apartments"):
        property_service.archive_property(property_item.id)
    with pytest.raises(ValueError, match="Apartment zugeordnet"):
        owner_service.delete_owner(second_owner.id)
    with pytest.raises(ValueError, match="enthält noch Apartments"):
        property_service.delete_property(property_item.id)

    apartment_service.archive_apartment(apartment.id)
    owner_service.archive_owner(second_owner.id)
    property_service.archive_property(property_item.id)

    assert apartment_service.list_apartments() == []
    assert property_service.list_properties() == []

    with pytest.raises(ValueError, match="Eigentümer muss"):
        apartment_service.reactivate_apartment(apartment.id)
    owner_service.reactivate_owner(second_owner.id)
    with pytest.raises(ValueError, match="Objekt muss"):
        apartment_service.reactivate_apartment(apartment.id)
    property_service.reactivate_property(property_item.id)
    apartment_service.reactivate_apartment(apartment.id)
    assert apartment_service.list_apartments()[0].is_active is True

    apartment_service.archive_apartment(apartment.id)
    apartment_service.delete_apartment(apartment.id)
    owner_service.delete_owner(second_owner.id)
    property_service.delete_property(property_item.id)

    assert apartment_service.list_apartments(include_archived=True) == []
    assert property_service.list_properties(include_archived=True) == []
    assert owner_service.get_owner(second_owner.id) is None
    with session_factory() as session:
        categories = set(session.scalars(select(AuditEvent.category)))
        audit_count = session.scalar(select(func.count()).select_from(AuditEvent))
    assert categories == {"apartment", "owner", "property"}
    assert audit_count == 15


def test_apartment_requires_active_owner_and_property(tmp_path) -> None:
    database_path = tmp_path / "required-assignments.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    service = ApartmentService(session_factory)

    with pytest.raises(ValueError, match="aktiven Eigentümer"):
        service.create_apartment(apartment_data(999, 999))


def test_accommodation_can_be_created_without_owner_or_property(tmp_path) -> None:
    database_path = tmp_path / "standalone-accommodation.db"
    run_migrations(database_path)
    session_factory = make_session_factory(create_database_engine(database_path))
    apartment_service = ApartmentService(session_factory)
    owner_service = OwnerService(session_factory)
    property_service = PropertyService(session_factory)

    apartment = apartment_service.create_apartment(apartment_data(None, None))
    stored = apartment_service.get_apartment(apartment.id)
    assert stored is not None
    assert is_unassigned_owner(stored.owner)
    assert is_unassigned_property(stored.property)
    assert owner_service.list_owners() == []
    assert property_service.list_properties() == []

    owner = owner_service.create_owner(owner_data("Nachgetragen"))
    property_item = property_service.create_property(property_data())
    apartment_service.update_apartment(apartment.id, apartment_data(owner.id, property_item.id))
    assigned = apartment_service.get_apartment(apartment.id)
    assert assigned is not None
    assert assigned.owner_id == owner.id
    assert assigned.property_id == property_item.id

    apartment_service.update_apartment(apartment.id, apartment_data(None, None))
    cleared = apartment_service.get_apartment(apartment.id)
    assert cleared is not None
    assert is_unassigned_owner(cleared.owner)
    assert is_unassigned_property(cleared.property)
