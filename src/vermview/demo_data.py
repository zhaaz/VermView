from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.services.customer_service import CustomerData, CustomerService
from vermview.services.owner_service import OwnerData, OwnerService
from vermview.services.property_apartment_service import (
    ApartmentData,
    ApartmentService,
    PropertyData,
    PropertyService,
)


@dataclass(frozen=True, slots=True)
class DemoDataSummary:
    owners: int
    properties: int
    apartments: int
    customers: int


def create_demo_data(data_dir: Path) -> DemoDataSummary:
    root = data_dir.expanduser().resolve()
    database_path = root / "data" / "vermview.db"
    if database_path.exists():
        raise ValueError(
            "Das Ziel enthält bereits eine Datenbank. Bitte ein neues, leeres "
            "Testverzeichnis verwenden."
        )
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    session_factory = make_session_factory(engine)

    owner_service = OwnerService(session_factory)
    property_service = PropertyService(session_factory)
    apartment_service = ApartmentService(session_factory)
    customer_service = CustomerService(session_factory)

    private_owner = owner_service.create_owner(
        OwnerData(
            owner_type="private",
            company_name=None,
            first_name="Sabine",
            last_name="Hoffmann",
            contact_person=None,
            email="sabine.hoffmann@example.test",
            phone="030 5550101",
            mobile="0170 5550101",
            street="Lindenweg",
            house_number="12",
            address_extra=None,
            postal_code="10115",
            city="Berlin",
            country="Deutschland",
            notes="Künstliche Testperson",
        )
    )
    company_owner = owner_service.create_owner(
        OwnerData(
            owner_type="company",
            company_name="Nordstadt Immobilien GmbH",
            first_name=None,
            last_name=None,
            contact_person="Jonas Richter",
            email="verwaltung@nordstadt.example.test",
            phone="040 5550200",
            mobile=None,
            street="Hafenstraße",
            house_number="8",
            address_extra="2. OG",
            postal_code="20457",
            city="Hamburg",
            country="Deutschland",
            notes="Künstliches Testunternehmen",
        )
    )

    central_property = property_service.create_property(
        PropertyData(
            code="ZENTRUM",
            name="Boardinghouse Zentrum",
            street="Marktstraße",
            house_number="24",
            address_extra=None,
            postal_code="10117",
            city="Berlin",
            country="Deutschland",
            guest_information="Schlüsselübergabe an der Rezeption im Erdgeschoss.",
            notes="Zentrale Testimmobilie",
        )
    )
    park_property = property_service.create_property(
        PropertyData(
            code="PARK",
            name="Gästehaus am Park",
            street="Parkallee",
            house_number="7",
            address_extra="Haus B",
            postal_code="14467",
            city="Potsdam",
            country="Deutschland",
            guest_information="Der Schlüsselsafe befindet sich rechts neben dem Eingang.",
            notes="Ruhige Testimmobilie",
        )
    )

    apartments = (
        ApartmentData(
            code="Z-01",
            name="Studio Markt",
            owner_id=private_owner.id,
            property_id=central_property.id,
            color="#4F6BED",
            description="Helles Studio im ersten Obergeschoss",
            size_sqm=31.5,
            max_guests=2,
            equipment="Küchenzeile, WLAN, Schreibtisch",
            notes=None,
        ),
        ApartmentData(
            code="Z-02",
            name="Apartment Hof",
            owner_id=company_owner.id,
            property_id=central_property.id,
            color="#2E8B57",
            description="Ruhiges Apartment zum Innenhof",
            size_sqm=42.0,
            max_guests=3,
            equipment="Küche, WLAN, Waschmaschine",
            notes=None,
        ),
        ApartmentData(
            code="P-01",
            name="Parkblick",
            owner_id=private_owner.id,
            property_id=park_property.id,
            color="#D97706",
            description="Apartment mit Blick zum Park",
            size_sqm=48.5,
            max_guests=4,
            equipment="Küche, Balkon, WLAN",
            notes=None,
        ),
        ApartmentData(
            code="P-02",
            name="Gartenstudio",
            owner_id=company_owner.id,
            property_id=park_property.id,
            color="#9333EA",
            description="Kompaktes Studio mit Gartenzugang",
            size_sqm=28.0,
            max_guests=2,
            equipment="Küchenzeile, Terrasse, WLAN",
            notes=None,
        ),
    )
    for apartment in apartments:
        apartment_service.create_apartment(apartment)

    customers = (
        CustomerData(
            customer_type="private",
            company_name=None,
            first_name="Anna",
            last_name="Becker",
            contact_person=None,
            email="anna.becker@example.test",
            phone="089 5550301",
            mobile="0171 5550301",
            street="Sonnenstraße",
            house_number="15",
            address_extra=None,
            postal_code="80331",
            city="München",
            country="Deutschland",
            notes="Künstliche Testkundin",
        ),
        CustomerData(
            customer_type="private",
            company_name=None,
            first_name="David",
            last_name="Klein",
            contact_person=None,
            email="david.klein@example.test",
            phone=None,
            mobile="0172 5550302",
            street="Rheinufer",
            house_number="3",
            address_extra=None,
            postal_code="50668",
            city="Köln",
            country="Deutschland",
            notes="Künstlicher Testkunde",
        ),
        CustomerData(
            customer_type="company",
            company_name="Beispiel Consulting AG",
            first_name=None,
            last_name=None,
            contact_person="Miriam Vogel",
            email="reisen@beispiel-consulting.example.test",
            phone="069 5550300",
            mobile=None,
            street="Mainzer Landstraße",
            house_number="50",
            address_extra=None,
            postal_code="60325",
            city="Frankfurt am Main",
            country="Deutschland",
            notes="Künstliches Testunternehmen",
        ),
    )
    for customer in customers:
        customer_service.create_customer(customer)

    return DemoDataSummary(
        owners=2,
        properties=2,
        apartments=len(apartments),
        customers=len(customers),
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Erzeugt ausschließlich künstliche VermView-Daten zum lokalen Testen."
    )
    parser.add_argument(
        "--data-dir",
        required=True,
        type=Path,
        help="Explizites Test-Datenverzeichnis; vorhandene Datenbanken werden nicht verändert.",
    )
    args = parser.parse_args(argv)
    try:
        summary = create_demo_data(args.data_dir)
    except ValueError as error:
        parser.error(str(error))

    root = args.data_dir.expanduser().resolve()
    print(
        "Demo-Daten erstellt: "
        f"{summary.owners} Eigentümer, {summary.properties} Objekte, "
        f"{summary.apartments} Apartments und {summary.customers} Kunden."
    )
    print(f"VermView-Datenverzeichnis: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
