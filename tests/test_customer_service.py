from sqlalchemy import func, select

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import AuditEvent
from vermview.services.customer_service import CustomerData, CustomerService


def customer_data(
    last_name: str = "Mustermann", *, customer_type: str = "private"
) -> CustomerData:
    is_company = customer_type == "company"
    return CustomerData(
        customer_type=customer_type,
        company_name="Muster GmbH" if is_company else None,
        first_name=None if is_company else "Max",
        last_name=None if is_company else last_name,
        contact_person="Erika Beispiel" if is_company else None,
        email="kontakt@example.test",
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


def test_customer_create_update_archive_reactivate_and_delete(tmp_path) -> None:
    database_path = tmp_path / "customers.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    service = CustomerService(session_factory)

    customer = service.create_customer(customer_data())
    company = service.create_customer(customer_data(customer_type="company"))

    assert customer.customer_number == "K-0001"
    assert customer.display_name == "Max Mustermann"
    assert company.customer_number == "K-0002"
    assert company.display_name == "Muster GmbH"

    service.update_customer(customer.id, customer_data("Musterfrau"))
    assert service.get_customer(customer.id).display_name == "Max Musterfrau"

    service.archive_customer(customer.id)
    assert [item.customer_number for item in service.list_customers()] == ["K-0002"]
    assert len(service.list_customers(include_archived=True)) == 2

    service.reactivate_customer(customer.id)
    assert service.get_customer(customer.id).is_active is True

    service.delete_customer(customer.id)
    assert service.get_customer(customer.id) is None

    with session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.category == "customer")
                .order_by(AuditEvent.id)
            )
        )
        audit_count = session.scalar(
            select(func.count()).select_from(AuditEvent).where(AuditEvent.category == "customer")
        )
    assert actions == ["created", "created", "updated", "archived", "reactivated", "deleted"]
    assert audit_count == 6


def test_customer_audit_ignores_repeated_noop_actions(tmp_path) -> None:
    database_path = tmp_path / "customer-audit.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)
    service = CustomerService(session_factory)

    customer = service.create_customer(customer_data())
    service.update_customer(customer.id, customer_data())
    service.archive_customer(customer.id)
    service.archive_customer(customer.id)
    service.reactivate_customer(customer.id)
    service.reactivate_customer(customer.id)

    with session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.category == "customer")
                .order_by(AuditEvent.id)
            )
        )
    assert actions == ["created", "archived", "reactivated"]
