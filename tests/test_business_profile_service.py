import pytest
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import AuditEvent
from vermview.services.business_profile_service import (
    BusinessProfileData,
    BusinessProfileService,
)


def profile_data(**changes) -> BusinessProfileData:
    values = {
        "company_name": "Mustervermietung GmbH",
        "first_name": None,
        "last_name": None,
        "contact_person": "Anna Beispiel",
        "street": "Ferienweg",
        "house_number": "12",
        "address_extra": None,
        "postal_code": "12345",
        "city": "Musterstadt",
        "country": "Deutschland",
        "email": "info@example.test",
        "phone": "+49 123 456789",
        "website": "https://example.test",
        "tax_number": "12/345/67890",
        "vat_id": "DE123456789",
        "bank_name": "Testbank",
        "iban": "DE02120300000000202051",
        "bic": "BYLADEM1001",
        "invoice_footer": "Vielen Dank für Ihren Aufenthalt.",
    }
    values.update(changes)
    return BusinessProfileData(**values)


def test_business_profile_is_created_updated_and_audited(tmp_path) -> None:
    database_path = tmp_path / "profile.db"
    run_migrations(database_path)
    session_factory = make_session_factory(create_database_engine(database_path))
    service = BusinessProfileService(session_factory)

    created = service.save_profile(profile_data())
    assert created.id == 1
    assert service.get_profile().company_name == "Mustervermietung GmbH"

    service.save_profile(profile_data(company_name="Neue Mustervermietung GmbH"))
    assert service.get_profile().company_name == "Neue Mustervermietung GmbH"
    with session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.category == "business_profile")
                .order_by(AuditEvent.id)
            )
        )
    assert actions == ["created", "updated"]


def test_business_profile_rejects_invalid_email(tmp_path) -> None:
    database_path = tmp_path / "profile.db"
    run_migrations(database_path)
    service = BusinessProfileService(make_session_factory(create_database_engine(database_path)))

    with pytest.raises(ValueError, match="E-Mail-Adresse"):
        service.save_profile(profile_data(email="ungueltig"))
