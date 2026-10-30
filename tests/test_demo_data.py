import pytest
from sqlalchemy import func, select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, AuditEvent, Customer, Owner, Property
from vermview.services.property_apartment_service import ApartmentService


def test_create_demo_data_builds_connected_master_data_and_refuses_existing_data(
    tmp_path,
) -> None:
    data_dir = tmp_path / "demo"

    summary = create_demo_data(data_dir)

    assert summary.owners == 2
    assert summary.properties == 2
    assert summary.apartments == 4
    assert summary.customers == 3

    database_path = data_dir / "data" / "vermview.db"
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    apartments = ApartmentService(session_factory).list_apartments()
    assert {item.code for item in apartments} == {"Z-01", "Z-02", "P-01", "P-02"}
    assert {item.owner.display_name for item in apartments} == {
        "Sabine Hoffmann",
        "Nordstadt Immobilien GmbH",
    }
    assert {item.property.name for item in apartments} == {
        "Boardinghouse Zentrum",
        "Gästehaus am Park",
    }

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Owner)) == 2
        assert session.scalar(select(func.count()).select_from(Property)) == 2
        assert session.scalar(select(func.count()).select_from(Apartment)) == 4
        assert session.scalar(select(func.count()).select_from(Customer)) == 3
        assert session.scalar(select(func.count()).select_from(AuditEvent)) == 11

    with pytest.raises(ValueError, match="bereits eine Datenbank"):
        create_demo_data(data_dir)

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AuditEvent)) == 11
