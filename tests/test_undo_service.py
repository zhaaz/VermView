from datetime import date
from decimal import Decimal

from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from vermview.database import create_database_engine, make_session_factory
from vermview.demo_data import create_demo_data
from vermview.models import Apartment, Customer
from vermview.services.booking_service import BookingData, BookingService
from vermview.services.booking_undo import (
    CreateBookingCommand,
    SplitBookingCommand,
    UpdateBookingCommand,
)
from vermview.services.undo_service import CallbackCommand, UndoManager
from vermview.ui.main_window import MainWindow


def _setup(tmp_path):  # noqa: ANN001, ANN202
    data_dir = tmp_path / "undo"
    create_demo_data(data_dir)
    session_factory = make_session_factory(
        create_database_engine(data_dir / "data" / "vermview.db")
    )
    with session_factory() as session:
        apartments = list(session.scalars(select(Apartment).order_by(Apartment.id)))
        customer_id = session.scalar(select(Customer.id).order_by(Customer.id))
    return session_factory, apartments, customer_id


def _booking_data(apartment_id: int, customer_id: int) -> BookingData:
    return BookingData(
        apartment_id=apartment_id,
        customer_id=customer_id,
        status="booked",
        arrival_date=date(2032, 3, 1),
        departure_date=date(2032, 3, 11),
        total_gross=Decimal("1000.00"),
        guest_name=None,
        guest_count=2,
        notes=None,
    )


def test_create_and_status_change_can_be_undone_and_redone(tmp_path) -> None:
    session_factory, apartments, customer_id = _setup(tmp_path)
    service = BookingService(session_factory)
    manager = UndoManager()
    data = _booking_data(apartments[0].id, customer_id)
    booking = service.create_booking(data)
    create_command = CreateBookingCommand(
        service,
        data,
        booking.id,
        booking.booking_number,
        f"Vorgang {booking.booking_number} angelegt",
    )
    manager.push_applied(create_command)

    assert manager.undo()
    assert manager.can_redo
    assert not manager.can_undo
    assert service.get_booking(booking.id) is None
    assert manager.redo()
    assert manager.can_undo
    recreated_id = create_command.booking_id
    assert service.get_booking(recreated_id).booking_number == booking.booking_number

    current = service.get_booking(recreated_id)
    before = BookingService.data_from_booking(current)
    after = BookingService.data_from_booking(current, status="completed")
    service.update_booking(recreated_id, after)
    manager.push_applied(
        UpdateBookingCommand(
            service, recreated_id, before, after, "Vorgang ausgecheckt"
        )
    )

    assert manager.undo()
    assert service.get_booking(recreated_id).status == "booked"
    assert manager.redo()
    assert service.get_booking(recreated_id).status == "completed"


def test_split_can_be_undone_and_redone_as_one_action(tmp_path) -> None:
    session_factory, apartments, customer_id = _setup(tmp_path)
    service = BookingService(session_factory)
    manager = UndoManager()
    original = service.create_booking(_booking_data(apartments[0].id, customer_id))
    original_data = BookingService.data_from_booking(original)
    first, second = service.split_booking(
        original.id,
        split_date=date(2032, 3, 6),
        second_apartment_id=apartments[1].id,
    )
    command = SplitBookingCommand(
        service,
        first.id,
        second.id,
        original_data,
        None,
        date(2032, 3, 6),
        apartments[1].id,
        "Vorgang geteilt",
    )
    manager.push_applied(command)

    assert manager.undo()
    restored = service.get_booking(first.id)
    assert restored.departure_date == date(2032, 3, 11)
    assert restored.total_gross == Decimal("1000.00")
    assert restored.split_group is None
    assert service.get_booking(second.id) is None

    assert manager.redo()
    assert service.get_booking(command.second_booking_id) is not None
    assert service.get_booking(first.id).departure_date == date(2032, 3, 6)


def test_main_window_shares_global_undo_manager_between_pages(tmp_path) -> None:
    session_factory, _apartments, _customer_id = _setup(tmp_path)
    database_path = tmp_path / "undo" / "data" / "vermview.db"
    app = QApplication.instance() or QApplication([])
    assert app is not None
    window = MainWindow(database_path, session_factory)

    for index in (1, 2, 3, 4, 5):
        assert window.pages.widget(index).undo_manager is window.undo_manager
    assert len(window.findChildren(QShortcut)) >= 2
    calendar = window.pages.widget(1)
    window.undo_manager.push_applied(
        CallbackCommand("Testaktion", lambda: None, lambda: None)
    )
    assert calendar.undo_button.isEnabled()
    assert window.undo_manager.undo()
    assert calendar.redo_button.isEnabled()
