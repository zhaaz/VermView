from decimal import Decimal

from PySide6.QtWidgets import QApplication, QComboBox, QDoubleSpinBox

from vermview.services.document_items import DocumentLineItem
from vermview.ui.document_editor_dialog import DocumentEditorDialog


class _DocumentService:
    @staticmethod
    def default_line_items(_booking_id: int) -> list[DocumentLineItem]:
        return [
            DocumentLineItem(
                description="Übernachtung",
                quantity=Decimal("6.00"),
                unit="Nächte",
                unit_gross=Decimal("120.00"),
                tax_rate=Decimal("7.00"),
            )
        ]


def test_document_editor_keeps_numeric_fields_readable(tmp_path) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    dialog = DocumentEditorDialog(
        kind="Angebot",
        booking_id=1,
        service=_DocumentService(),
        preview_dir=tmp_path,
    )
    dialog.show()
    app.processEvents()

    quantity = dialog.table.cellWidget(0, 1)
    price = dialog.table.cellWidget(0, 3)
    tax = dialog.table.cellWidget(0, 4)
    assert isinstance(quantity, QDoubleSpinBox)
    assert isinstance(price, QDoubleSpinBox)
    assert isinstance(tax, QComboBox)
    assert dialog.table.rowHeight(0) >= 44
    assert quantity.width() >= 115
    assert price.width() >= 160
    assert tax.width() >= 120
