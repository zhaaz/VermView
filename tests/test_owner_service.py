from sqlalchemy import func, select

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import AuditEvent
from vermview.services.owner_service import OwnerData, OwnerService


def owner_data(last_name: str = "Mustermann") -> OwnerData:
    return OwnerData(
        owner_type="private",
        company_name=None,
        first_name="Max",
        last_name=last_name,
        contact_person=None,
        email="max@example.test",
        phone="0123 456789",
        mobile=None,
        street="Musterstraße",
        house_number="1",
        address_extra=None,
        postal_code="12345",
        city="Musterstadt",
        country="Deutschland",
        notes=None,
    )


def test_owner_create_update_archive_reactivate_and_delete(tmp_path) -> None:
    database_path = tmp_path / "owners.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    service = OwnerService(session_factory)

    owner = service.create_owner(owner_data())
    assert owner.owner_number == "E-0001"
    assert [item.display_name for item in service.list_owners()] == ["Max Mustermann"]

    service.update_owner(owner.id, owner_data("Musterfrau"))
    assert service.get_owner(owner.id).display_name == "Max Musterfrau"

    service.archive_owner(owner.id)
    assert service.list_owners() == []
    assert len(service.list_owners(include_archived=True)) == 1

    service.reactivate_owner(owner.id)
    assert [item.display_name for item in service.list_owners()] == ["Max Musterfrau"]

    service.delete_owner(owner.id)
    assert service.list_owners(include_archived=True) == []

    with session_factory() as session:
        audit_count = session.scalar(select(func.count()).select_from(AuditEvent))
    assert audit_count == 5
