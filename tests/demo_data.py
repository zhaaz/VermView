from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import Apartment, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.business_profile_service import (
    BusinessProfileData,
    BusinessProfileService,
)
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
    bookings: int = 0
    business_profile: bool = False


def create_demo_data(data_dir: Path, *, comprehensive: bool = False) -> DemoDataSummary:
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
    booking_service = BookingService(session_factory)
    business_profile_service = BusinessProfileService(session_factory)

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

    apartment_data = [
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
    ]
    if comprehensive:
        colors = ("#2563EB", "#059669", "#EA580C", "#7C3AED", "#DB2777", "#0891B2")
        for prefix, property_item in (("Z", central_property), ("P", park_property)):
            for number in range(3, 11):
                apartment_data.append(
                    ApartmentData(
                        code=f"{prefix}-{number:02d}",
                        name=(
                            f"City Apartment {number}"
                            if prefix == "Z"
                            else f"Park Apartment {number}"
                        ),
                        owner_id=(private_owner.id if number % 2 else company_owner.id),
                        property_id=property_item.id,
                        color=colors[(number - 3) % len(colors)],
                        description="Künstliche Testunterkunft für den Programmtest",
                        size_sqm=float(25 + number * 3),
                        max_guests=2 + (number % 4),
                        equipment="Küche, WLAN, Arbeitsplatz, Handtücher",
                        notes="Nur für Tests – keine echte Unterkunft",
                    )
                )
    apartments = [apartment_service.create_apartment(apartment) for apartment in apartment_data]

    customer_data = [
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
    ]
    if comprehensive:
        customer_data.extend(
            (
                CustomerData(
                    customer_type="private",
                    company_name=None,
                    first_name="Leonie",
                    last_name="Wagner",
                    contact_person=None,
                    email="leonie.wagner@example.test",
                    phone="0711 5550401",
                    mobile="0173 5550401",
                    street="Königstraße",
                    house_number="21",
                    address_extra=None,
                    postal_code="70173",
                    city="Stuttgart",
                    country="Deutschland",
                    notes="Künstliche Testkundin",
                ),
                CustomerData(
                    customer_type="company",
                    company_name="Testwerk Projektservice GmbH",
                    first_name=None,
                    last_name=None,
                    contact_person="Paul Neumann",
                    email="buchung@testwerk.example.test",
                    phone="0211 5550402",
                    mobile=None,
                    street="Medienhafen",
                    house_number="9",
                    address_extra="Gebäude C",
                    postal_code="40221",
                    city="Düsseldorf",
                    country="Deutschland",
                    notes="Künstliches Testunternehmen",
                ),
            )
        )
    customers = [customer_service.create_customer(customer) for customer in customer_data]

    booking_count = 0
    if comprehensive:
        business_profile_service.save_profile(
            BusinessProfileData(
                company_name="VermView Testvermietung GmbH",
                first_name=None,
                last_name=None,
                contact_person="Tina Test",
                street="Beispielstraße",
                house_number="100",
                address_extra="Haus A",
                postal_code="10115",
                city="Berlin",
                country="Deutschland",
                email="kontakt@vermview-test.example.test",
                phone="030 5550999",
                website="https://vermview-test.example.test",
                tax_number="12/345/67890",
                vat_id="DE123456789",
                bank_name="Testbank Berlin",
                iban="DE02120300000000202051",
                bic="BYLADEM1001",
                invoice_footer="Testdaten – dieses Dokument ist nicht zur Abrechnung bestimmt.",
            )
        )
        booking_count = _create_comprehensive_bookings(
            booking_service=booking_service,
            apartments=apartments,
            customers=customers,
        )

    return DemoDataSummary(
        owners=2,
        properties=2,
        apartments=len(apartments),
        customers=len(customers),
        bookings=booking_count,
        business_profile=comprehensive,
    )


def _create_comprehensive_bookings(
    *,
    booking_service: BookingService,
    apartments: list[Apartment],
    customers: list[Customer],
) -> int:
    today = date.today()
    scenarios = (
        (5, 4, "reserved", 4, Decimal("420.00"), 2),
        (18, 5, "booked", 7, Decimal("840.00"), 2),
        (35, 6, "offer", 3, Decimal("285.00"), 1),
        (60, 7, "reserved", 10, Decimal("1190.00"), 2),
        (95, 8, "booked", 5, Decimal("625.00"), 2),
        (150, 9, "offer", 14, Decimal("1540.00"), 2),
        (240, 10, "reserved", 6, Decimal("690.00"), 2),
        (330, 11, "booked", 8, Decimal("960.00"), 3),
        (430, 12, "reserved", 12, Decimal("1380.00"), 2),
        (560, 13, "booked", 9, Decimal("1080.00"), 2),
        (730, 14, "offer", 5, Decimal("575.00"), 2),
        (900, 15, "reserved", 11, Decimal("1320.00"), 4),
    )
    count = 0
    for index, (offset, apartment_index, status, nights, price, guests) in enumerate(scenarios):
        arrival = today + timedelta(days=offset)
        booking_service.create_booking(
            BookingData(
                apartment_id=apartments[apartment_index].id,
                customer_id=customers[index % len(customers)].id,
                status=status,
                arrival_date=arrival,
                departure_date=arrival + timedelta(days=nights),
                total_gross=price,
                guest_name=None,
                guest_count=guests,
                notes="Künstlicher Testvorgang",
            )
        )
        count += 1

    past_arrival = today - timedelta(days=45)
    completed_data = BookingData(
        apartment_id=apartments[16].id,
        customer_id=customers[2].id,
        status="booked",
        arrival_date=past_arrival,
        departure_date=past_arrival + timedelta(days=6),
        total_gross=Decimal("720.00"),
        guest_name=None,
        guest_count=2,
        notes="Abgeschlossener künstlicher Testvorgang",
    )
    completed = booking_service.create_booking(completed_data)
    booking_service.update_booking(
        completed.id,
        replace(completed_data, status="completed"),
    )
    count += 1

    cancelled_arrival = today + timedelta(days=28)
    cancelled_data = BookingData(
        apartment_id=apartments[17].id,
        customer_id=customers[3].id,
        status="booked",
        arrival_date=cancelled_arrival,
        departure_date=cancelled_arrival + timedelta(days=4),
        total_gross=Decimal("460.00"),
        guest_name=None,
        guest_count=2,
        notes="Stornierter künstlicher Testvorgang",
    )
    cancelled = booking_service.create_booking(cancelled_data)
    booking_service.update_booking(
        cancelled.id,
        replace(cancelled_data, status="cancelled"),
    )
    return count + 1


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
        summary = create_demo_data(args.data_dir, comprehensive=True)
    except ValueError as error:
        parser.error(str(error))

    root = args.data_dir.expanduser().resolve()
    print(
        "Demo-Daten erstellt: "
        f"{summary.owners} Eigentümer, {summary.properties} Objekte, "
        f"{summary.apartments} Unterkünfte, {summary.customers} Kunden und "
        f"{summary.bookings} Vorgänge."
    )
    print("Eigene Stammdaten wurden ebenfalls mit künstlichen Angaben vorbelegt.")
    print(f"VermView-Datenverzeichnis: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
