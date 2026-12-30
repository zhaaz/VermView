from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from vermview.database import create_database_engine, make_session_factory, run_migrations
from vermview.models import Apartment
from vermview.ui.booking_dialog import BookingDialog, CustomerDialog


def test_new_customer_and_search(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    path = tmp_path / "data" / "test.db"
    run_migrations(path)
    factory = make_session_factory(create_database_engine(path))
    room = Apartment(id=1, code="AP01", name="Apartment", max_guests=3)
    dialog = BookingDialog(factory, [room], [])
    dialog.resize(984, 620)
    dialog.show()
    app.processEvents()
    assert dialog.status.geometry().bottom() < dialog.source.geometry().top()
    assert not dialog.reservation_deadline.isVisible()
    dialog.notes.setPlainText("Beibehalten")
    names = iter(["Maya", "Wiener"])

    def accept_customer(editor):
        editor.customer_type.setCurrentIndex(editor.customer_type.findData("private"))
        editor.last_name.setText(next(names))
        return CustomerDialog.DialogCode.Accepted

    monkeypatch.setattr(CustomerDialog, "exec", accept_customer)
    dialog.new_customer_button.click()
    combo = dialog.customer
    first = combo.currentData()
    assert first and "Maya" in dialog.customer_details.text()
    dialog.new_customer_button.click()
    assert first != combo.currentData()
    assert "Wiener" in combo.currentText()
    combo.showPopup()
    QTest.keyClicks(combo.search, "aYA")
    assert combo.proxy.rowCount() == 1
    QTest.keyClick(combo.search, Qt.Key.Key_Return)
    assert combo.currentData() == first
    combo.showPopup()
    QTest.keyClicks(combo.search, "xyz")
    assert combo.proxy.rowCount() == 0
    QTest.keyClick(combo.search, Qt.Key.Key_Escape)
    assert combo.currentData() == first
    assert dialog.notes.toPlainText() == "Beibehalten"
    dialog.close()


def test_status_colors_and_source(tmp_path):
    from datetime import date
    from decimal import Decimal
    from vermview.models import Booking, Customer
    from vermview.ui.application_settings import load_booking_colors

    app = QApplication.instance() or QApplication([])
    path = tmp_path / "data" / "test.db"
    run_migrations(path)
    factory = make_session_factory(create_database_engine(path))
    room = Apartment(id=1, code="AP01", name="Apartment", max_guests=3)
    customer = Customer(id=1, customer_number="K-0001", last_name="Wiener")
    dialog = BookingDialog(factory, [room], [customer])
    dialog._load_booking(Booking(
        status="booked", source="booking_com", apartment_id=1, customer_id=1,
        arrival_date=date(2027, 1, 8), departure_date=date(2027, 1, 10),
        total_gross=Decimal("100"), guest_count=1,
    ))
    assert dialog.status.currentData() == "booking_com"
    assert dialog.booking_data().status == "booked"
    dialog.status.setCurrentIndex(dialog.status.findData("booked"))
    assert dialog.booking_data().source == "direct"
    dialog.source.setCurrentIndex(1)
    assert dialog.status.currentData() == "booking_com"
    assert dialog.booking_data().source == "booking_com"
    for i in range(dialog.status.count()):
        icon = dialog.status.itemIcon(i).pixmap(16, 16).toImage()
        assert icon.pixelColor(5, 5).name() == load_booking_colors()[dialog.status.itemData(i)].lower()
    dialog.close()
