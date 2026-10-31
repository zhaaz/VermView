from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session, sessionmaker

from vermview import __version__
from vermview.models import AuditEvent, BusinessProfile


@dataclass(frozen=True, slots=True)
class BusinessProfileData:
    company_name: str | None
    first_name: str | None
    last_name: str | None
    contact_person: str | None
    street: str | None
    house_number: str | None
    address_extra: str | None
    postal_code: str | None
    city: str | None
    country: str
    email: str | None
    phone: str | None
    website: str | None
    tax_number: str | None
    vat_id: str | None
    bank_name: str | None
    iban: str | None
    bic: str | None
    invoice_footer: str | None


class BusinessProfileService:
    PROFILE_ID = 1

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_profile(self) -> BusinessProfile | None:
        with self._session_factory() as session:
            return session.get(BusinessProfile, self.PROFILE_ID)

    def save_profile(self, data: BusinessProfileData) -> BusinessProfile:
        if data.email and "@" not in data.email:
            raise ValueError("Bitte eine gültige E-Mail-Adresse eingeben.")
        values = asdict(data)
        with self._session_factory.begin() as session:
            profile = session.get(BusinessProfile, self.PROFILE_ID)
            if profile is None:
                profile = BusinessProfile(id=self.PROFILE_ID, **values)
                session.add(profile)
                session.flush()
                action = "created"
                changes = values
                summary = "Eigene Stammdaten angelegt"
            else:
                before = {field: getattr(profile, field) for field in values}
                changes = {
                    field: {"old": before[field], "new": value}
                    for field, value in values.items()
                    if before[field] != value
                }
                for field, value in values.items():
                    setattr(profile, field, value)
                action = "updated"
                summary = "Eigene Stammdaten geändert"
            if changes:
                session.add(
                    AuditEvent(
                        category="business_profile",
                        action=action,
                        entity_type="business_profile",
                        entity_id=self.PROFILE_ID,
                        summary=summary,
                        changes_json=json.dumps(changes, ensure_ascii=False, default=str),
                        app_version=__version__,
                    )
                )
            return profile
