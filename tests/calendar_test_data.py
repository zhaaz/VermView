from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Booking, Customer, Owner, Property
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.customer_service import CustomerData, CustomerService
from vermview.services.owner_service import OwnerData, OwnerService
from vermview.services.property_apartment_service import (
    ApartmentData,
    ApartmentService,
    PropertyData,
    PropertyService,
)


def load_calendar_test_package(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        counts = (
            session.scalar(select(func.count()).select_from(Apartment)) or 0,
            session.scalar(select(func.count()).select_from(Customer)) or 0,
            session.scalar(select(func.count()).select_from(Booking)) or 0,
            session.scalar(select(func.count()).select_from(Owner)) or 0,
            session.scalar(select(func.count()).select_from(Property)) or 0,
        )
    if any(counts):
        raise ValueError(
            "Das Testdatenpaket kann nur in ein leeres Projekt geladen werden. "
            "Vorhandene Daten wurden nicht verändert."
        )

    owner = OwnerService(session_factory).create_owner(
        OwnerData(
            owner_type="company",
            company_name="VermView Testbetrieb",
            first_name=None,
            last_name=None,
            contact_person="Testperson",
            email="test@example.test",
            phone=None,
            mobile=None,
            street="Teststraße",
            house_number="1",
            address_extra=None,
            postal_code="10115",
            city="Berlin",
            country="Deutschland",
            notes="Automatisch erzeugte Testdaten",
        )
    )
    property_item = PropertyService(session_factory).create_property(
        PropertyData(
            code="TEST",
            name="Test-Apartments",
            street="Teststraße",
            house_number="1",
            address_extra=None,
            postal_code="10115",
            city="Berlin",
            country="Deutschland",
            guest_information=None,
            notes="Automatisch erzeugte Testdaten",
        )
    )
    apartment_service = ApartmentService(session_factory)
    apartments = [
        apartment_service.create_apartment(
            ApartmentData(
                code=f"A-{number:02d}",
                name=name,
                owner_id=owner.id,
                property_id=property_item.id,
                color=color,
                description=None,
                size_sqm=None,
                max_guests=4,
                equipment=None,
                notes="Testunterkunft",
            )
        )
        for number, (name, color) in enumerate(
            (
                ("Stadtblick", "#2563EB"),
                ("Garten", "#16A34A"),
                ("Loft", "#9333EA"),
                ("Studio", "#EA580C"),
            ),
            start=1,
        )
    ]
    customer_service = CustomerService(session_factory)
    customers = [
        customer_service.create_customer(
            CustomerData(
                customer_type="private",
                company_name=None,
                first_name=first_name,
                last_name=last_name,
                contact_person=None,
                email=f"{first_name.lower()}.{last_name.lower()}@example.test",
                phone=None,
                mobile=None,
                street="Musterweg",
                house_number=str(index),
                address_extra=None,
                postal_code="10115",
                city="Berlin",
                country="Deutschland",
                notes="Testkunde",
            )
        )
        for index, (first_name, last_name) in enumerate(
            (("Anna", "Mustermann"), ("Ben", "Schneider"), ("Clara", "Wagner")),
            start=1,
        )
    ]

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    scenarios = (
        (0, 0, 1, 5, "booked", "direct", 2, Decimal("560.00")),
        (1, 1, 4, 8, "booked", "booking_com", 3, Decimal("640.00")),
        (2, 2, 7, 12, "offer", "direct", 1, Decimal("480.00")),
        (0, 0, 7, 11, "booked", "direct", 2, Decimal("420.00")),
        (0, 1, 14, 20, "booked", "booking_com", 2, Decimal("720.00")),
        (2, 3, -8, -2, "completed", "direct", 2, Decimal("600.00")),
    )
    booking_service = BookingService(session_factory)
    for customer_index, apartment_index, start, end, status, source, guests, total in scenarios:
        data = BookingData(
            apartment_id=apartments[apartment_index].id,
            customer_id=customers[customer_index].id,
            status="booked" if status == "completed" else status,
            arrival_date=monday + timedelta(days=start),
            departure_date=monday + timedelta(days=end),
            total_gross=total,
            guest_name=None,
            guest_count=guests,
            notes="Automatisch erzeugter Kalender-Testfall",
            source=source,
        )
        booking = booking_service.create_booking(data)
        if status == "completed":
            booking_service.update_booking(
                booking.id, BookingService.data_from_booking(booking, status="completed")
            )
    return len(scenarios)
