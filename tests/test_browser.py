from datetime import date, timedelta
from decimal import Decimal

import pytest
from PySide6.QtWidgets import QApplication

from tests.demo_data import create_demo_data
from vermview.browser import Desk
from vermview.paths import resolve_app_paths
from vermview.ui.booking_dialog import BookingDialog
from vermview.ui.calendar_v2 import DAY_WIDTH, LABEL_WIDTH, ROW_HEIGHT, CalendarCanvas


def test_browser_roundtrip(tmp_path, monkeypatch):
    folder = tmp_path / "web"
    monkeypatch.setenv("VERMVIEW_DATA_DIR", str(folder))
    paths = resolve_app_paths()
    with pytest.raises(ValueError):
        Desk(paths)
    assert not paths.database.exists()
    create_demo_data(folder, comprehensive=True)
    desk = Desk(paths)
    state = desk.state()
    room = state["rooms"][0]["id"]
    client = desk.action("/client", {"last_name": "Muster", "first_name": "Marie"})
    data = dict(
        start="2040-03-01",
        end="2040-03-04",
        price="85.50",
        mode="night",
        room=room,
        customer=client["id"],
        guest="",
        count=1,
        status="booked",
        notes="",
        source="direct",
    )
    key = desk.action("/save", data)["id"]
    b = desk.book.get_booking(key)
    assert b.total_gross == Decimal("256.50")
    with pytest.raises(ValueError):
        desk.action("/save", data)
    desk.action("/save", dict(data, start="2040-03-04", end="2040-03-07"))
    change = dict(data, id=key, stamp=str(b.updated_at), mode="flat", price="100")
    desk.action("/save", change)
    with pytest.raises(ValueError):
        desk.action("/save", change)
    b = desk.book.get_booking(key)
    request = dict(id=key, stamp=str(b.updated_at), rate="7")
    assert desk.action("/preview", request).startswith(b"%PDF")
    assert not desk.book.has_invoice(key)
    desk.action("/issue", request)
    assert desk.action("/pdf", request).startswith(b"%PDF")
    assert desk.invoices.get_invoice_for_booking(key).gross_amount == Decimal("100")
    with pytest.raises(ValueError):
        desk.action("/issue", request)

    app = QApplication.instance() or QApplication([])
    assert app
    canvas = CalendarCanvas()
    canvas.data.apartments.append(b.apartment)
    rect = canvas._period_rect(room, canvas.start_date, canvas.start_date + timedelta(days=3))
    assert rect.x() == LABEL_WIDTH + DAY_WIDTH // 2
    assert rect.width() == 3 * DAY_WIDTH - 1
    following = canvas._period_rect(
        room, canvas.start_date + timedelta(days=3), canvas.start_date + timedelta(days=4)
    )
    assert following.left() - rect.right() - 1 == 1
    assert rect.height() == ROW_HEIGHT - 1
    dialog = BookingDialog(
        desk.factory,
        [b.apartment],
        [b.customer],
        initial_arrival_date=date(2040, 3, 1),
        initial_departure_date=date(2040, 3, 4),
    )
    dialog.price_mode.setCurrentIndex(1)
    dialog.nightly.setValue(85.50)
    assert dialog.booking_data().total_gross == Decimal("256.50")
    dialog.departure_date.setDate(dialog.departure_date.date().addDays(1))
    assert dialog.booking_data().total_gross == Decimal("342.00")
