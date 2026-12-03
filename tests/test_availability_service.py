from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, AuditEvent, Customer
from vermview.services.block_service import BlockData, BlockService
from vermview.services.booking_service import BookingData, BookingService


def make_booking(
    apartment_id: int,
    customer_id: int,
    *,
    status: str,
    start: date,
    end: date,
) -> BookingData:
    return BookingData(
        apartment_id=apartment_id,
        customer_id=customer_id,
        status=status,
        arrival_date=start,
        departure_date=end,
        total_gross=Decimal("300.00"),
        guest_name=None,
        guest_count=1,
        notes=None,
    )


def test_same_day_changeovers_and_all_active_statuses_block_overlaps(tmp_path) -> None:
    data_dir = tmp_path / "availability"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    booking_service = BookingService(session_factory)
    block_service = BlockService(session_factory)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
        customer_ids = list(session.scalars(select(Customer.id).order_by(Customer.id)))
    assert apartment_id is not None

    first_data = make_booking(
        apartment_id,
        customer_ids[0],
        status="booked",
        start=date(2026, 12, 3),
        end=date(2026, 12, 5),
    )
    first = booking_service.create_booking(first_data)

    following = booking_service.create_booking(
        make_booking(
            apartment_id,
            customer_ids[1],
            status="reserved",
            start=date(2026, 12, 5),
            end=date(2026, 12, 6),
        )
    )
    assert following.booking_number == "V-0002"

    with pytest.raises(ValueError, match="V-0001"):
        booking_service.create_booking(
            make_booking(
                apartment_id,
                customer_ids[1],
                status="reserved",
                start=date(2026, 12, 4),
                end=date(2026, 12, 6),
            )
        )

    with pytest.raises(ValueError, match="V-0001"):
        booking_service.create_booking(
            make_booking(
                apartment_id,
                customer_ids[2],
                status="offer",
                start=date(2026, 12, 4),
                end=date(2026, 12, 5),
            )
        )
    offer = booking_service.create_booking(
        make_booking(
            apartment_id,
            customer_ids[2],
            status="offer",
            start=date(2026, 12, 6),
            end=date(2026, 12, 8),
        )
    )
    assert offer.booking_number == "V-0003"

    block = block_service.create_block(
        BlockData(
            apartment_id=apartment_id,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 11),
            reason="maintenance",
            notes="Heizung prüfen",
        )
    )
    assert block.id is not None
    with pytest.raises(ValueError, match="Sperrzeit"):
        booking_service.create_booking(
            make_booking(
                apartment_id,
                customer_ids[0],
                status="booked",
                start=date(2026, 12, 11),
                end=date(2026, 12, 12),
            )
        )
    with pytest.raises(ValueError, match="Sperrzeit"):
        booking_service.create_booking(
            make_booking(
                apartment_id,
                customer_ids[0],
                status="offer",
                start=date(2026, 12, 10),
                end=date(2026, 12, 11),
            )
        )

    with pytest.raises(ValueError, match="V-0001"):
        block_service.create_block(
            BlockData(
                apartment_id=apartment_id,
                start_date=date(2026, 12, 4),
                end_date=date(2026, 12, 4),
                reason="cleaning",
                notes=None,
            )
        )

    booking_service.update_booking(first.id, replace(first_data, status="cancelled"))
    booking_service.create_booking(
        make_booking(
            apartment_id,
            customer_ids[0],
            status="reserved",
            start=date(2026, 12, 3),
            end=date(2026, 12, 5),
        )
    )


def test_block_service_crud_validation_and_audit(tmp_path) -> None:
    data_dir = tmp_path / "blocks"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    service = BlockService(session_factory)
    with session_factory() as session:
        apartment_id = session.scalar(select(Apartment.id).order_by(Apartment.id))
    assert apartment_id is not None

    data = BlockData(
        apartment_id=apartment_id,
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 2),
        reason="owner_use",
        notes="Test-Eigennutzung",
    )
    block = service.create_block(data)
    service.update_block(
        block.id,
        replace(
            data,
            start_date=date(2027, 2, 3),
            end_date=date(2027, 2, 4),
            notes="Termin verschoben",
        ),
    )
    stored = service.get_block(block.id)
    assert stored is not None
    assert stored.start_date == date(2027, 2, 3)
    assert stored.notes == "Termin verschoben"

    with pytest.raises(ValueError, match="Ende"):
        service.create_block(
            replace(data, start_date=date(2027, 3, 2), end_date=date(2027, 3, 1))
        )
    with pytest.raises(ValueError, match="Grund"):
        service.create_block(replace(data, reason="invalid"))

    service.delete_block(block.id)
    assert service.list_blocks() == []
    with session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(AuditEvent.category == "block")
                .order_by(AuditEvent.id)
            )
        )
    assert actions == ["created", "updated", "deleted"]
