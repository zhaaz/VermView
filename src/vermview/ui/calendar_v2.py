from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass
from datetime import date, timedelta

from PySide6.QtCore import QDate, QEvent, QPoint, QRect, QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QContextMenuEvent,
    QFont,
    QMouseEvent,
    QPainter,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDateEdit,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QToolTip,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import Apartment, Booking
from vermview.services.block_service import BlockService
from vermview.services.booking_service import BookingService
from vermview.services.booking_undo import (
    CreateBookingCommand,
    SplitBookingCommand,
    UpdateBookingCommand,
)
from vermview.services.calendar_category_service import CalendarCategoryService
from vermview.services.customer_service import CustomerService
from vermview.services.german_holidays import nationwide_german_holidays
from vermview.services.occupancy_service import CalendarData, OccupancyService
from vermview.services.property_apartment_service import ApartmentData, ApartmentService
from vermview.services.undo_service import (
    CallbackCommand,
    CreateEntityCommand,
    UndoManager,
    data_from_model,
)
from vermview.ui.apartment_dialog import ApartmentDialog
from vermview.ui.application_settings import (
    ApplicationPreferences,
    load_application_preferences,
    load_booking_colors,
)
from vermview.services.invoice_service import InvoiceService
from vermview.ui.document_editor_dialog import DocumentEditorDialog
from vermview.ui.booking_dialog import DELETED_RESULT, BookingDialog
from vermview.ui.buttons import action_button
from vermview.ui.calendar_category_dialog import CalendarCategoryDialog
from vermview.ui.category_block_dialog import CategoryBlockDialog
from vermview.ui.split_booking_dialog import SplitBookingDialog

DAY_WIDTH = 30
LABEL_WIDTH = 235
MONTH_HEIGHT = 22
DAY_HEADER_HEIGHT = 34
HEADER_HEIGHT = MONTH_HEIGHT + DAY_HEADER_HEIGHT
ROW_HEIGHT = 21
BAR_HEIGHT = ROW_HEIGHT - 1
WEEKDAY_NAMES = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
MONTH_NAMES = (
    "",
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
)
BLOCK_STYLE = {
    "cleaning": ("#14B8A6", "🧹 Reinigung"),
    "maintenance": ("#F97316", "🔧 Wartung"),
    "owner_use": ("#8B5CF6", "⌂ Eigennutzung"),
    "other": ("#64748B", "• Sperrzeit"),
}


@dataclass(slots=True)
class BookingGeometry:
    rect: QRect
    booking: Booking


class PannableScrollArea(QScrollArea):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pan_position: QPoint | None = None
        self._pan_widget: QWidget | None = None
        self.viewport().installEventFilter(self)

    def setWidget(self, widget: QWidget) -> None:  # noqa: N802
        super().setWidget(widget)
        widget.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: ANN001, N802
        if event.type() == QEvent.Type.MouseButtonPress and (
            event.button() == Qt.MouseButton.MiddleButton
        ):
            self._pan_position = event.globalPosition().toPoint()
            self._pan_widget = watched if isinstance(watched, QWidget) else self.viewport()
            self._pan_widget.grabMouse()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return True
        if event.type() == QEvent.Type.MouseMove and self._pan_position is not None:
            position = event.globalPosition().toPoint()
            delta = position.x() - self._pan_position.x()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta
            )
            self._pan_position = position
            return True
        if event.type() == QEvent.Type.MouseButtonRelease and (
            event.button() == Qt.MouseButton.MiddleButton
            and self._pan_position is not None
        ):
            if self._pan_widget is not None and self._pan_widget.mouseGrabber() is self._pan_widget:
                self._pan_widget.releaseMouse()
            self._pan_position = None
            self._pan_widget = None
            self.unsetCursor()
            return True
        return super().eventFilter(watched, event)


class CalendarCanvas(QWidget):
    booking_opened = Signal(int)
    selection_changed = Signal(int)
    group_requested = Signal()
    copy_requested = Signal(int)
    apartment_opened = Signal(int)
    range_selected = Signal(int, object, object)
    booking_rescheduled = Signal(int, int, object, object)
    split_requested = Signal(int, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.start_date = date.today()
        self.days = 42
        self.data = CalendarData([], [], [])
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.copy_action = QAction("Buchung kopieren", self)
        self.copy_action.setShortcut("Ctrl+D")
        self.copy_action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.addAction(self.copy_action)
        self.copy_action.triggered.connect(self._copy_selected)
        self._select_booking(None)
        self.show_cancelled = False
        self.booking_colors = load_booking_colors()
        settings = QSettings()
        settings.beginGroup("calendar/booking_overrides")
        self.booking_overrides = {
            key: str(settings.value(key)) for key in settings.childKeys()
        }
        self._booking_geometries: list[BookingGeometry] = []
        self._press_point: QPoint | None = None
        self._press_date: date | None = None
        self._drag_booking: Booking | None = None
        self._drag_mode: str | None = None
        self._drag_apartment_id: int | None = None
        self._drag_arrival: date | None = None
        self._drag_departure: date | None = None
        self._selection_apartment_id: int | None = None
        self._selection_start: date | None = None
        self._selection_end: date | None = None
        self._horizontal_offset = 0
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._update_size()

    def sizeHint(self) -> QSize:
        return QSize(
            LABEL_WIDTH + self.days * DAY_WIDTH,
            HEADER_HEIGHT + max(1, len(self.data.apartments)) * ROW_HEIGHT,
        )

    def set_calendar(
        self, start_date: date, days: int, data: CalendarData, *, show_cancelled: bool
    ) -> None:
        self.start_date = start_date
        self.days = days
        self.data = data
        self._select_booking(None)
        self.show_cancelled = show_cancelled
        self._update_size()
        self.update()

    def _update_size(self) -> None:
        self.setMinimumSize(
            LABEL_WIDTH + self.days * DAY_WIDTH,
            HEADER_HEIGHT + max(1, len(self.data.apartments)) * ROW_HEIGHT,
        )

    def paintEvent(self, _event) -> None:  # noqa: ANN001, N802
        painter = QPainter(self)
        font = painter.font()
        font.setPixelSize(13)
        painter.setFont(font)
        self._booking_geometries.clear()
        self._paint_background(painter)
        self._paint_header(painter)
        self._paint_rows(painter)
        # Row backgrounds cover the header grid. Restore the day boundaries below.
        dark = self._is_dark()
        for index in range(self.days):
            x = LABEL_WIDTH + index * DAY_WIDTH
            first = (self.start_date + timedelta(days=index)).day == 1
            color = "#64748B" if first else ("#475569" if dark else "#CBD5E1")
            painter.fillRect(x - 1, HEADER_HEIGHT, 1, self.height() - HEADER_HEIGHT, QColor(color))
        self._paint_blocks(painter)
        self._paint_bookings(painter)
        self._paint_preview(painter)
        self._paint_pinned_labels(painter)

    def set_horizontal_offset(self, offset: int) -> None:
        self._horizontal_offset = offset
        self.update()

    def _paint_pinned_labels(self, painter: QPainter) -> None:
        x = self._horizontal_offset
        dark = self._is_dark()
        painter.fillRect(
            QRect(x, 0, LABEL_WIDTH, HEADER_HEIGHT),
            QColor("#1E293B" if dark else "#F1F5F9"),
        )
        painter.setPen(QColor("#E2E8F0" if dark else "#334155"))
        font = QFont(painter.font())
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(
            QRect(x + 14, 0, LABEL_WIDTH - 20, HEADER_HEIGHT),
            Qt.AlignmentFlag.AlignVCenter,
            "Unterkunft",
        )
        font.setBold(False)
        painter.setFont(font)
        for row, apartment in enumerate(self.data.apartments):
            y = HEADER_HEIGHT + row * ROW_HEIGHT
            apartment_color = QColor(apartment.color)
            painter.fillRect(QRect(x, y, LABEL_WIDTH, ROW_HEIGHT), apartment_color)
            painter.setPen(self._contrast_color(apartment_color))
            painter.drawText(
                QRect(x + 7, y, LABEL_WIDTH - 12, ROW_HEIGHT),
                Qt.AlignmentFlag.AlignVCenter,
                f"{apartment.code} – {apartment.name}  ·  max. {apartment.max_guests}",
            )
            painter.setPen(QColor("#475569" if dark else "#CBD5E1"))
            painter.drawLine(x, y + ROW_HEIGHT - 1, x + LABEL_WIDTH, y + ROW_HEIGHT - 1)
        painter.setPen(QPen(QColor("#64748B"), 2))
        painter.drawLine(x + LABEL_WIDTH - 1, 0, x + LABEL_WIDTH - 1, self.height())

    def _paint_background(self, painter: QPainter) -> None:
        dark = self._is_dark()
        painter.fillRect(self.rect(), QColor("#0F172A" if dark else "#FFFFFF"))
        painter.fillRect(
            QRect(0, 0, LABEL_WIDTH, self.height()),
            QColor("#111827" if dark else "#F8FAFC"),
        )
        painter.fillRect(
            QRect(LABEL_WIDTH, 0, self.width() - LABEL_WIDTH, HEADER_HEIGHT),
            QColor("#1E293B" if dark else "#F1F5F9"),
        )

    def _paint_header(self, painter: QPainter) -> None:
        dark = self._is_dark()
        painter.setPen(QColor("#E2E8F0" if dark else "#334155"))
        title_font = QFont(painter.font())
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.drawText(
            QRect(14, 0, LABEL_WIDTH - 20, HEADER_HEIGHT),
            Qt.AlignmentFlag.AlignVCenter,
            "Unterkunft",
        )
        self._paint_month_groups(painter)
        regular_font = QFont(painter.font())
        regular_font.setBold(False)
        painter.setFont(regular_font)
        holidays = self._holidays()
        for index in range(self.days):
            current = self.start_date + timedelta(days=index)
            x = LABEL_WIDTH + index * DAY_WIDTH
            rect = QRect(x, MONTH_HEIGHT, DAY_WIDTH, DAY_HEADER_HEIGHT)
            if current.weekday() >= 5:
                painter.fillRect(rect, QColor("#293548" if dark else "#E2E8F0"))
            if current in holidays:
                painter.fillRect(rect, QColor("#33272C" if dark else "#FDF1F2"))
            if current == date.today():
                painter.fillRect(
                    rect.adjusted(2, 2, -2, -2),
                    QColor("#1E3A5F" if dark else "#EAF2FC"),
                )
                painter.fillRect(
                    QRect(rect.left() + 5, rect.bottom() - 2, rect.width() - 10, 2),
                    QColor("#60A5FA" if dark else "#3B82F6"),
                )
            painter.setPen(QColor("#CBD5E1" if dark else "#475569"))
            painter.drawText(
                QRect(x, MONTH_HEIGHT, DAY_WIDTH, 16),
                Qt.AlignmentFlag.AlignCenter,
                WEEKDAY_NAMES[current.weekday()],
            )
            number_font = QFont(painter.font())
            number_font.setBold(True)
            painter.setFont(number_font)
            painter.drawText(
                QRect(x, MONTH_HEIGHT + 16, DAY_WIDTH, 16),
                Qt.AlignmentFlag.AlignCenter,
                str(current.day),
            )
            number_font.setBold(False)
            painter.setFont(number_font)
            painter.setPen(QColor("#475569" if dark else "#CBD5E1"))
            painter.drawLine(x - 1, MONTH_HEIGHT, x - 1, HEADER_HEIGHT - 1)
        painter.setPen(QColor("#94A3B8"))
        painter.drawLine(0, HEADER_HEIGHT - 1, self.width(), HEADER_HEIGHT - 1)
        painter.drawLine(LABEL_WIDTH - 1, 0, LABEL_WIDTH - 1, self.height())

    def _paint_month_groups(self, painter: QPainter) -> None:
        dark = self._is_dark()
        index = 0
        while index < self.days:
            current = self.start_date + timedelta(days=index)
            end = index + 1
            while end < self.days:
                candidate = self.start_date + timedelta(days=end)
                if (candidate.year, candidate.month) != (current.year, current.month):
                    break
                end += 1
            x = LABEL_WIDTH + index * DAY_WIDTH
            width = (end - index) * DAY_WIDTH
            painter.fillRect(
                QRect(x, 0, width, MONTH_HEIGHT),
                QColor("#243247" if dark else "#E8EEF7"),
            )
            painter.setPen(QColor("#E2E8F0" if dark else "#334155"))
            painter.drawText(
                QRect(x, 0, width, MONTH_HEIGHT),
                Qt.AlignmentFlag.AlignCenter,
                f"{MONTH_NAMES[current.month]} {current.year}",
            )
            painter.setPen(QPen(QColor("#64748B"), 2))
            painter.drawLine(x, 0, x, self.height())
            index = end

    def _paint_rows(self, painter: QPainter) -> None:
        dark = self._is_dark()
        holidays = self._holidays()
        for row, apartment in enumerate(self.data.apartments):
            y = HEADER_HEIGHT + row * ROW_HEIGHT
            if row % 2:
                painter.fillRect(
                    QRect(0, y, self.width(), ROW_HEIGHT),
                    QColor("#111B2C" if dark else "#FAFBFD"),
                )
            for day_index in range(self.days):
                current = self.start_date + timedelta(days=day_index)
                x = LABEL_WIDTH + day_index * DAY_WIDTH
                if current.weekday() >= 5:
                    painter.fillRect(
                        QRect(x, y, DAY_WIDTH, ROW_HEIGHT),
                        QColor("#172033" if dark else "#F8FAFC"),
                    )
                if current in holidays:
                    painter.fillRect(
                        QRect(x, y, DAY_WIDTH, ROW_HEIGHT),
                        QColor("#35281E" if dark else "#FFF7ED"),
                    )
                if current == date.today():
                    painter.fillRect(
                        QRect(x, y, DAY_WIDTH, ROW_HEIGHT),
                        QColor("#1E3A5F" if dark else "#EAF2FC"),
                    )
            apartment_color = QColor(apartment.color)
            painter.fillRect(QRect(0, y, LABEL_WIDTH, ROW_HEIGHT), apartment_color)
            painter.setPen(self._contrast_color(apartment_color))
            painter.drawText(
                QRect(7, y, LABEL_WIDTH - 12, ROW_HEIGHT),
                Qt.AlignmentFlag.AlignVCenter,
                f"{apartment.code} – {apartment.name}  ·  max. {apartment.max_guests}",
            )
            painter.setPen(QColor("#475569" if dark else "#CBD5E1"))
            painter.drawLine(0, y + ROW_HEIGHT - 1, self.width(), y + ROW_HEIGHT - 1)

    def _paint_bookings(self, painter: QPainter) -> None:
        row_by_apartment = {item.id: row for row, item in enumerate(self.data.apartments)}
        visible_end = self.start_date + timedelta(days=self.days)
        for booking in self.data.bookings:
            if booking.status == "cancelled" and not self.show_cancelled:
                continue
            row = row_by_apartment.get(booking.apartment_id)
            if row is None:
                continue
            if booking.departure_date < self.start_date or booking.arrival_date >= visible_end:
                continue
            rect = self._period_rect(
                booking.apartment_id, booking.arrival_date, booking.departure_date
            )
            if rect is None:
                continue
            rect = rect.intersected(QRect(LABEL_WIDTH, 0, self.days * DAY_WIDTH, self.height()))
            color = QColor(self._booking_color(booking))
            painter.setPen(QPen(color.darker(115), 1))
            painter.setBrush(color)
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
            painter.setPen(self._contrast_color(color))
            guest = booking.guest_name or booking.customer.last_name
            if not guest:
                guest = booking.customer.company_name or booking.customer.display_name
            text = f"{guest} · {booking.guest_count} Pers."
            area = rect.adjusted(3, 0, -2, 0)
            metrics = painter.fontMetrics()
            if metrics.horizontalAdvance(text) > area.width():
                text = metrics.elidedText(guest, Qt.TextElideMode.ElideRight, area.width())
                if text in ("", "…"):
                    text = guest[:1]
            painter.drawText(
                area,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                text,
            )
            if booking.id in self.selected_ids:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor('#101828'), 1))
                painter.drawRect(rect.adjusted(0, 0, -1, -1))
                painter.setPen(QPen(QColor('#FFFFFF'), 2))
                painter.drawRect(rect.adjusted(2, 2, -2, -2))
            self._booking_geometries.append(BookingGeometry(rect, booking))

    def _paint_blocks(self, painter: QPainter) -> None:
        row_by_apartment = {item.id: row for row, item in enumerate(self.data.apartments)}
        visible_end = self.start_date + timedelta(days=self.days)
        for block in self.data.blocks:
            row = row_by_apartment.get(block.apartment_id)
            if row is None:
                continue
            start = max(block.start_date, self.start_date)
            end = min(block.end_date + timedelta(days=1), visible_end)
            if end <= start:
                continue
            x = LABEL_WIDTH + (start - self.start_date).days * DAY_WIDTH
            width = max(12, (end - start).days * DAY_WIDTH - 1)
            y = HEADER_HEIGHT + row * ROW_HEIGHT + (ROW_HEIGHT - BAR_HEIGHT) // 2
            rect = QRect(x, y, width, BAR_HEIGHT)
            if block.category is not None:
                color = block.category.color
                label = f"{block.category.symbol or '•'} {block.category.name}"
            else:
                color, label = BLOCK_STYLE.get(block.reason, BLOCK_STYLE["other"])
            painter.setPen(QPen(QColor(color).darker(120), 1, Qt.PenStyle.DashLine))
            painter.setBrush(QColor(color))
            painter.drawRect(rect.adjusted(0, 0, -1, -1))
            painter.setPen(self._contrast_color(QColor(color)))
            painter.drawText(
                rect.adjusted(3, 0, -2, 0),
                Qt.AlignmentFlag.AlignVCenter,
                label,
            )

    def _paint_preview(self, painter: QPainter) -> None:
        if self._drag_arrival is not None and self._drag_departure is not None:
            apartment_id = self._drag_apartment_id
            rect = self._period_rect(apartment_id, self._drag_arrival, self._drag_departure)
            if rect is not None:
                painter.setBrush(QColor(37, 99, 235, 70))
                painter.setPen(QPen(QColor("#1D4ED8"), 2, Qt.PenStyle.DashLine))
                painter.drawRect(rect.adjusted(0, 0, -1, -1))
        elif self._selection_start is not None and self._selection_end is not None:
            start = min(self._selection_start, self._selection_end)
            end = max(self._selection_start, self._selection_end) + timedelta(days=1)
            rect = self._period_rect(self._selection_apartment_id, start, end)
            if rect is not None:
                painter.fillRect(rect, QColor(59, 130, 246, 55))
                painter.setPen(QPen(QColor("#2563EB"), 2))
                painter.drawRect(rect)

    def _period_rect(
        self, apartment_id: int | None, start: date, end: date
    ) -> QRect | None:
        if apartment_id is None:
            return None
        row = next(
            (index for index, item in enumerate(self.data.apartments) if item.id == apartment_id),
            None,
        )
        if row is None:
            return None
        x = LABEL_WIDTH + (start - self.start_date).days * DAY_WIDTH + DAY_WIDTH // 2
        width = max(12, (end - start).days * DAY_WIDTH - 1)
        y = HEADER_HEIGHT + row * ROW_HEIGHT + (ROW_HEIGHT - BAR_HEIGHT) // 2
        return QRect(x, y, width, BAR_HEIGHT)

    def _select_booking(self, booking_id: int | None, toggle=False) -> None:
        if not toggle:
            self.selected_ids: list[int] = []
        if booking_id is not None:
            if booking_id in self.selected_ids:
                self.selected_ids.remove(booking_id)
            else:
                self.selected_ids.append(booking_id)
        self.copy_action.setEnabled(len(self.selected_ids) == 1)
        self.selection_changed.emit(len(self.selected_ids))
        self.update()

    def _copy_selected(self) -> None:
        if len(self.selected_ids) == 1:
            self.copy_requested.emit(self.selected_ids[0])

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._select_booking(None)
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        point = event.position().toPoint()
        self.setFocus()
        self._press_point = point
        self._press_date = self._date_at(point.x())
        geometry = self._booking_at(point)
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self._clear_interaction()
            if geometry:
                self._select_booking(geometry.booking.id, toggle=True)
            return
        self._select_booking(geometry.booking.id if geometry else None)
        if geometry is not None:
            self._drag_booking = geometry.booking
            self._drag_apartment_id = geometry.booking.apartment_id
            self._drag_arrival = geometry.booking.arrival_date
            self._drag_departure = geometry.booking.departure_date
            visible_end = self.start_date + timedelta(days=self.days)
            if (
                abs(point.x() - geometry.rect.left()) <= 8
                and geometry.booking.arrival_date >= self.start_date
            ):
                self._drag_mode = "resize_start"
            elif (
                abs(point.x() - geometry.rect.right()) <= 8
                and geometry.booking.departure_date <= visible_end
            ):
                self._drag_mode = "resize_end"
            else:
                self._drag_mode = "move"
            self.grabMouse()
            return
        apartment = self._apartment_at(point.y())
        selected_date = self._date_at(point.x())
        if apartment is not None and selected_date is not None and point.x() >= LABEL_WIDTH:
            self._selection_apartment_id = apartment.id
            self._selection_start = selected_date
            self._selection_end = selected_date
            self.grabMouse()
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        point = event.position().toPoint()
        current_date = self._date_at(point.x())
        if self._drag_booking is not None and current_date is not None:
            booking = self._drag_booking
            if self._drag_mode == "move" and self._press_date is not None:
                delta = (current_date - self._press_date).days
                self._drag_arrival = booking.arrival_date + timedelta(days=delta)
                self._drag_departure = booking.departure_date + timedelta(days=delta)
                apartment = self._apartment_at(point.y())
                if apartment is not None:
                    self._drag_apartment_id = apartment.id
            elif self._drag_mode == "resize_start":
                self._drag_arrival = min(
                    current_date, booking.departure_date - timedelta(days=1)
                )
            elif self._drag_mode == "resize_end":
                self._drag_departure = max(
                    current_date,
                    booking.arrival_date + timedelta(days=1),
                )
            self.update()
            return
        if self._selection_start is not None and current_date is not None:
            self._selection_end = current_date
            self.update()
            return
        geometry = self._booking_at(point)
        if geometry is None:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        elif abs(point.x() - geometry.rect.left()) <= 8 or abs(
            point.x() - geometry.rect.right()
        ) <= 8:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mouseReleaseEvent(event)
        if self._drag_booking is not None:
            booking = self._drag_booking
            changed = (
                self._drag_apartment_id != booking.apartment_id
                or self._drag_arrival != booking.arrival_date
                or self._drag_departure != booking.departure_date
            )
            if changed:
                booking_id = booking.id
                apartment_id = self._drag_apartment_id
                arrival = self._drag_arrival
                departure = self._drag_departure
                self._clear_interaction()
                self.booking_rescheduled.emit(
                    booking_id,
                    apartment_id,
                    arrival,
                    departure,
                )
                return
        elif (
            self._selection_apartment_id is not None
            and self._selection_start is not None
            and self._selection_end is not None
        ):
            apartment_id = self._selection_apartment_id
            start = min(self._selection_start, self._selection_end)
            end = max(self._selection_start, self._selection_end) + timedelta(days=1)
            self._clear_interaction()
            self.range_selected.emit(apartment_id, start, end)
            return
        self._clear_interaction()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        point = event.position().toPoint()
        geometry = self._booking_at(point)
        if geometry is not None:
            self.booking_opened.emit(geometry.booking.id)
            self._clear_interaction()
            return
        if self._in_pinned_label(point.x()):
            apartment = self._apartment_at(point.y())
            if apartment is not None:
                self.apartment_opened.emit(apartment.id)
                self._clear_interaction()

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        geometry = self._booking_at(event.pos())
        if geometry is None:
            return
        menu = QMenu(self)
        open_action = QAction("Vorgang öffnen", menu)
        split_action = QAction("An diesem Tag teilen …", menu)
        if geometry.booking.id not in self.selected_ids:
            self._select_booking(geometry.booking.id)
        if len(self.selected_ids) > 1:
            group = menu.addAction(f"Sammelrechnung erstellen ({len(self.selected_ids)})")
            if menu.exec(event.globalPos()) == group:
                self.group_requested.emit()
            return
        menu.addAction(open_action)
        copy_action = menu.addAction("Buchung kopieren")
        copy_action.setShortcut(self.copy_action.shortcut())
        copy_action.setShortcutVisibleInContextMenu(True)
        menu.addAction(split_action)
        color_action = menu.addAction("Farbe für diesen Vorgang ändern …")
        reset_action = menu.addAction("Standardfarbe verwenden")
        key = self._booking_color_key(geometry.booking)
        reset_action.setEnabled(key in self.booking_overrides)
        chosen = menu.exec(event.globalPos())
        if chosen == open_action:
            self.booking_opened.emit(geometry.booking.id)
        elif chosen == copy_action:
            self._copy_selected()
        elif chosen == split_action:
            suggested = self._date_at(event.pos().x())
            self.split_requested.emit(geometry.booking.id, suggested)
        elif chosen == color_action:
            color = QColorDialog.getColor(
                QColor(self._booking_color(geometry.booking)), self, "Buchungsfarbe wählen"
            )
            if color.isValid():
                self.booking_overrides[key] = color.name()
                QSettings().setValue(f"calendar/booking_overrides/{key}", color.name())
                self.update()
        elif chosen == reset_action:
            self.booking_overrides.pop(key, None)
            QSettings().remove(f"calendar/booking_overrides/{key}")
            self.update()

    def leaveEvent(self, event) -> None:  # noqa: ANN001, N802
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    def event(self, event) -> bool:  # noqa: ANN001
        if event.type() == QEvent.Type.ToolTip:
            point = event.pos()
            geometry = self._booking_at(point)
            if geometry is not None:
                booking = geometry.booking
                source = "Booking.com" if booking.source == "booking_com" else "Direkt"
                QToolTip.showText(
                    event.globalPos(),
                    f"{booking.booking_number} · {source}\n"
                    f"{booking.customer.display_name}\n"
                    f"{booking.arrival_date:%d.%m.%Y} – {booking.departure_date:%d.%m.%Y}",
                    self,
                )
                return True
        return super().event(event)

    def _clear_interaction(self) -> None:
        if self.mouseGrabber() is self:
            self.releaseMouse()
        self._press_point = None
        self._press_date = None
        self._drag_booking = None
        self._drag_mode = None
        self._drag_apartment_id = None
        self._drag_arrival = None
        self._drag_departure = None
        self._selection_apartment_id = None
        self._selection_start = None
        self._selection_end = None
        self.update()

    def _booking_at(self, point: QPoint) -> BookingGeometry | None:
        if self._in_pinned_label(point.x()):
            return None
        return next(
            (
                geometry
                for geometry in reversed(self._booking_geometries)
                if geometry.rect.contains(point)
            ),
            None,
        )

    def _apartment_at(self, y: int) -> Apartment | None:
        row = (y - HEADER_HEIGHT) // ROW_HEIGHT
        if 0 <= row < len(self.data.apartments):
            return self.data.apartments[row]
        return None

    def _date_at(self, x: int) -> date | None:
        if x < LABEL_WIDTH or self._in_pinned_label(x):
            return None
        index = (x - LABEL_WIDTH) // DAY_WIDTH
        if 0 <= index < self.days:
            return self.start_date + timedelta(days=index)
        return None

    def _in_pinned_label(self, x: int) -> bool:
        return self._horizontal_offset <= x < self._horizontal_offset + LABEL_WIDTH

    def _holidays(self) -> dict[date, str]:
        years = {
            self.start_date.year,
            (self.start_date + timedelta(days=self.days)).year,
        }
        result: dict[date, str] = {}
        for year in years:
            result.update(nationwide_german_holidays(year))
        return result

    @staticmethod
    def _is_dark() -> bool:
        return QSettings().value("appearance/dark_mode", False, type=bool)

    @staticmethod
    def _booking_color_key(booking: Booking) -> str:
        return f"{booking.booking_number}_{booking.created_at.isoformat()}"

    def _booking_color(self, booking: Booking) -> str:
        override = self.booking_overrides.get(self._booking_color_key(booking))
        if override is not None and QColor(override).isValid():
            return override
        if booking.status == "cancelled":
            key = "cancelled"
        elif booking.status == "completed" or booking.departure_date < date.today():
            key = "completed"
        elif booking.status == "offer":
            key = "offer"
        elif booking.source == "booking_com":
            key = "booking_com"
        else:
            key = "booked"
        return self.booking_colors[key]

    @staticmethod
    def _contrast_color(color: QColor) -> QColor:
        luminance = 0.299 * color.red() + 0.587 * color.green() + 0.114 * color.blue()
        return QColor("#0F172A" if luminance > 165 else "#FFFFFF")


class CalendarV2Page(QWidget):
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        undo_manager: UndoManager | None = None,
    ) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.occupancy_service = OccupancyService(session_factory)
        self.booking_service = BookingService(session_factory)
        self.block_service = BlockService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self.customer_service = CustomerService(session_factory)
        self.category_service = CalendarCategoryService(session_factory)
        self.undo_manager = undo_manager or UndoManager(self)
        self._calendar_start = date(date.today().year, 1, 1)
        self._booking_dialog_open = False
        self._build_ui()
        self.apply_preferences(load_application_preferences())
        self.undo_manager.state_changed.connect(self._undo_state_changed)
        self.undo_manager.failed.connect(
            lambda title, message: QMessageBox.warning(self, title, message)
            if self.undo_manager.parent() is self
            else None
        )
        self._update_undo_actions()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 6, 20, 8)
        layout.setSpacing(4)
        self.categories_button = action_button("Kategorien …", "medium")
        self.new_entry_button = action_button("+ Kalendereintrag", "long")

        navigation = QHBoxLayout()
        self.today_button = action_button("Heute", "short")
        self.jump_date = QDateEdit(QDate.currentDate())
        self.jump_date.setCalendarPopup(True)
        self.jump_date.setDisplayFormat("dd.MM.yyyy")
        self.jump_date.setMinimumWidth(145)
        self.jump_button = action_button("Datum anzeigen", "medium")
        self.period = QComboBox()
        self.period.addItem("4 Wochen", 28)
        self.period.addItem("6 Wochen", 42)
        self.period.addItem("8 Wochen", 56)
        self.period.addItem("1 Jahr", 365)
        self.period.addItem("2 Jahre", 730)
        self.period.setCurrentIndex(3)
        self.show_cancelled = QCheckBox("Stornierte anzeigen")
        self.undo_button = action_button("↶ Rückgängig", "medium")
        self.redo_button = action_button("↷ Wiederholen", "medium")
        navigation.addWidget(QLabel("Kalender", objectName="CardTitle"))
        navigation.addWidget(self.today_button)
        navigation.addSpacing(8)
        self.jump_label = QLabel("Springen zu:")
        navigation.addWidget(self.jump_label)
        navigation.addWidget(self.jump_date)
        navigation.addWidget(self.jump_button)
        navigation.addWidget(QLabel("Ansicht:"))
        navigation.addWidget(self.period)
        navigation.addWidget(self.show_cancelled)
        navigation.addStretch(1)
        self.tools_grid = QGridLayout()
        self.tools_grid.setVerticalSpacing(4)
        self.filters = QWidget()
        self.filters.setLayout(navigation)
        navigation.setContentsMargins(0, 0, 0, 0)
        self.actions = QWidget()
        actions = QHBoxLayout(self.actions)
        actions.setContentsMargins(0, 0, 0, 0)
        actions.addStretch(1)
        self.group_button = QPushButton("Sammelrechnung (0)")
        self.group_button.setEnabled(False)
        self.group_button.setToolTip("Mit Umschalt + Klick weitere Buchungen auswählen")
        actions.addWidget(self.group_button)
        actions.addWidget(self.new_entry_button)
        actions.addWidget(self.categories_button)
        actions.addWidget(self.undo_button)
        actions.addWidget(self.redo_button)
        self.tools_grid.setColumnStretch(0, 1)
        self.tools_grid.addWidget(self.filters, 0, 0)
        self.tools_grid.addWidget(self.actions, 1, 0)
        layout.addLayout(self.tools_grid)

        self.canvas = CalendarCanvas()
        self.canvas.selection_changed.connect(self._selection_changed)
        self.canvas.group_requested.connect(self._group_invoice)
        self.group_button.clicked.connect(self._group_invoice)
        self.scroll = PannableScrollArea()
        self.scroll.setWidget(self.canvas)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.scroll.horizontalScrollBar().valueChanged.connect(
            self.canvas.set_horizontal_offset
        )
        layout.addWidget(self.scroll, 1)

        self.today_button.clicked.connect(self._go_today)
        self.jump_button.clicked.connect(self._jump_to_selected_date)
        self.jump_date.editingFinished.connect(self._jump_to_selected_date)
        self.period.currentIndexChanged.connect(self.refresh)
        self.show_cancelled.toggled.connect(self.refresh)
        self.undo_button.clicked.connect(self.undo_manager.undo)
        self.redo_button.clicked.connect(self.undo_manager.redo)
        self.categories_button.clicked.connect(self._open_categories)
        self.new_entry_button.clicked.connect(self._create_category_entry)
        self.canvas.booking_opened.connect(self._open_booking)
        self.canvas.copy_requested.connect(self._copy_booking)
        self.canvas.apartment_opened.connect(self._open_apartment)
        self.canvas.range_selected.connect(self._create_booking)
        self.canvas.booking_rescheduled.connect(self._reschedule_booking)
        self.canvas.split_requested.connect(self._split_booking)

    def _undo_state_changed(self) -> None:
        self._update_undo_actions()
        self.refresh()

    def _update_undo_actions(self) -> None:
        self.undo_button.setEnabled(self.undo_manager.can_undo)
        self.redo_button.setEnabled(self.undo_manager.can_redo)
        self.undo_button.setToolTip(
            f"Rückgängig: {self.undo_manager.undo_text}"
            if self.undo_manager.undo_text
            else "Keine Aktion zum Rückgängigmachen"
        )
        self.redo_button.setToolTip(
            f"Wiederholen: {self.undo_manager.redo_text}"
            if self.undo_manager.redo_text
            else "Keine Aktion zum Wiederholen"
        )

    def refresh(self) -> None:
        days = int(self.period.currentData())
        end = self._calendar_start + timedelta(days=days)
        data = self.occupancy_service.calendar_data(
            start_date=self._calendar_start, end_date=end
        )
        self.canvas.set_calendar(
            self._calendar_start,
            days,
            data,
            show_cancelled=self.show_cancelled.isChecked(),
        )

    def apply_preferences(self, preferences: ApplicationPreferences) -> None:
        self.canvas.booking_colors = load_booking_colors()
        self.canvas.update()
        period_index = self.period.findData(preferences.calendar_period_days)
        if period_index >= 0 and self.period.currentIndex() != period_index:
            self.period.blockSignals(True)
            self.period.setCurrentIndex(period_index)
            self.period.blockSignals(False)
        self.show_cancelled.blockSignals(True)
        self.show_cancelled.setChecked(preferences.show_cancelled)
        self.show_cancelled.blockSignals(False)
        self.refresh()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        margins = self.layout().contentsMargins()
        available = event.size().width() - margins.left() - margins.right()
        required = (
            self.filters.sizeHint().width()
            + self.actions.sizeHint().width()
            + self.tools_grid.horizontalSpacing()
        )
        position = (0, 1) if available >= required else (1, 0)
        index = self.tools_grid.indexOf(self.actions)
        if self.tools_grid.getItemPosition(index)[:2] != position:
            self.tools_grid.removeWidget(self.actions)
            self.tools_grid.addWidget(self.actions, *position)

    def _go_today(self) -> None:
        self.jump_date.setDate(QDate.currentDate())
        self._show_date(date.today())

    def _jump_to_selected_date(self) -> None:
        selected = self.jump_date.date()
        self._show_date(date(selected.year(), selected.month(), selected.day()))

    def _show_date(self, target: date) -> None:
        days = int(self.period.currentData())
        visible_end = self._calendar_start + timedelta(days=days)
        if not self._calendar_start <= target < visible_end:
            self._calendar_start = (
                date(target.year, 1, 1)
                if days >= 365
                else target - timedelta(days=days // 2)
            )
            self.refresh()
        QTimer.singleShot(0, lambda: self._scroll_to_date(target))

    def _scroll_to_today(self) -> None:
        self._scroll_to_date(date.today())

    def _scroll_to_date(self, target: date) -> None:
        day_index = (target - self._calendar_start).days
        if not 0 <= day_index < self.canvas.days:
            return
        target_left = LABEL_WIDTH + day_index * DAY_WIDTH
        self.scroll.horizontalScrollBar().setValue(target_left - LABEL_WIDTH)

    def _selection_changed(self, count: int) -> None:
        self.group_button.setText(f"Sammelrechnung ({count})")
        self.group_button.setEnabled(count >= 2)

    def _group_invoice(self) -> None:
        ids = tuple(self.canvas.selected_ids)
        if len(ids) < 2:
            return
        root = Path(self.session_factory.kw["bind"].url.database).parent.parent
        service = InvoiceService(self.session_factory, root / "documents" / "invoices")
        try:
            service.default_line_items(ids)
        except (ValueError, LookupError) as error:
            QMessageBox.warning(self, "Sammelrechnung", str(error))
            return
        dialog = DocumentEditorDialog(
            kind="Sammelrechnung", booking_id=ids, service=service,
            preview_dir=service.preview_dir, parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            QMessageBox.information(
                self, "Sammelrechnung",
                f"{dialog.created_document.invoice_number} für {len(ids)} Buchungen gespeichert.",
            )

    def _copy_booking(self, booking_id: int) -> None:
        original = self.booking_service.get_booking(booking_id)
        if original is not None:
            self._create_booking(
                original.apartment_id, original.arrival_date, original.departure_date, original
            )

    def _create_booking(
        self, apartment_id: int, arrival: date, departure: date, original: Booking | None = None
    ) -> None:
        if self._booking_dialog_open:
            return
        apartments = self.apartment_service.list_apartments()
        customers = self.customer_service.list_customers()
        if not apartments:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine Unterkunft anlegen.",
            )
            return
        self._booking_dialog_open = True
        try:
            dialog = BookingDialog(
                self.session_factory,
                apartments,
                customers,
                parent=self,
                initial_apartment_id=apartment_id,
                initial_arrival_date=arrival,
                initial_departure_date=departure,
            )
            if original is not None:
                dialog.prefill_copy(original)
            result = dialog.exec()
        finally:
            self._booking_dialog_open = False
        if result == QDialog.DialogCode.Accepted:
            try:
                data = dialog.booking_data()
                booking = self.booking_service.create_booking(data)
                self.undo_manager.push_applied(
                    CreateBookingCommand(
                        self.booking_service,
                        data,
                        booking.id,
                        booking.booking_number,
                        f"Vorgang {booking.booking_number} angelegt",
                    )
                )
                dialog.invoice_after_save(booking.id)
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Vorgang nicht angelegt", str(error))

    def _open_booking(self, booking_id: int) -> None:
        if self._booking_dialog_open:
            return
        booking = self.booking_service.get_booking(booking_id)
        if booking is None:
            self.refresh()
            return
        self._booking_dialog_open = True
        try:
            dialog = BookingDialog(
                self.session_factory,
                self.apartment_service.list_apartments(),
                self.customer_service.list_customers(),
                booking,
                self,
            )
            result = dialog.exec()
        finally:
            self._booking_dialog_open = False
        if result == DELETED_RESULT:
            self.refresh()
        elif result == QDialog.DialogCode.Accepted:
            try:
                before = BookingService.data_from_booking(booking)
                after = dialog.booking_data()
                self.booking_service.update_booking(booking.id, after)
                self.undo_manager.push_applied(
                    UpdateBookingCommand(
                        self.booking_service,
                        booking.id,
                        before,
                        after,
                        f"Vorgang {booking.booking_number} geändert",
                    )
                )
                dialog.invoice_after_save(booking.id)
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _reschedule_booking(
        self, booking_id: int, apartment_id: int, arrival: date, departure: date
    ) -> None:
        booking = self.booking_service.get_booking(booking_id)
        if booking is None:
            self.refresh()
            return
        before = BookingService.data_from_booking(booking)
        after = BookingService.data_from_booking(
            booking,
            apartment_id=apartment_id,
            arrival_date=arrival,
            departure_date=departure,
        )
        try:
            self.booking_service.reschedule_booking(
                booking_id,
                apartment_id=apartment_id,
                arrival_date=arrival,
                departure_date=departure,
            )
            self.undo_manager.push_applied(
                UpdateBookingCommand(
                    self.booking_service,
                    booking_id,
                    before,
                    after,
                    f"Vorgang {booking.booking_number} im Kalender verschoben",
                )
            )
        except Exception as error:
            QMessageBox.warning(self, "Verschieben nicht möglich", str(error))
        self.refresh()

    def _split_booking(self, booking_id: int, suggested: date | None) -> None:
        booking = self.booking_service.get_booking(booking_id)
        if booking is None:
            self.refresh()
            return
        qdate = None
        if suggested is not None:
            from PySide6.QtCore import QDate

            qdate = QDate(*suggested.timetuple()[:3])
        dialog = SplitBookingDialog(
            booking,
            self.apartment_service.list_apartments(),
            qdate,
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            original_data = BookingService.data_from_booking(booking)
            split_date = dialog.split_date.date().toPython()
            second_apartment_id = dialog.apartment.currentData()
            first, second = self.booking_service.split_booking(
                booking.id,
                split_date=split_date,
                second_apartment_id=second_apartment_id,
            )
            self.undo_manager.push_applied(
                SplitBookingCommand(
                    self.booking_service,
                    first.id,
                    second.id,
                    original_data,
                    booking.split_group,
                    split_date,
                    second_apartment_id,
                    f"Vorgang {booking.booking_number} geteilt",
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Vorgang nicht geteilt", str(error))

    def _open_apartment(self, apartment_id: int) -> None:
        apartment = self.apartment_service.get_apartment(apartment_id)
        if apartment is None:
            self.refresh()
            return
        from vermview.services.owner_service import OwnerService
        from vermview.services.property_apartment_service import PropertyService

        owners = OwnerService(self.session_factory).list_owners()
        properties = PropertyService(self.session_factory).list_properties()
        dialog = ApartmentDialog(
            self.session_factory, owners, properties, apartment, self
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                before = data_from_model(ApartmentData, apartment)
                after = dialog.apartment_data()
                self.apartment_service.update_apartment(
                    apartment.id, after
                )
                self.undo_manager.push_applied(
                    CallbackCommand(
                        f"Unterkunft {apartment.code} geändert",
                        lambda: self.apartment_service.update_apartment(
                            apartment.id, before
                        ),
                        lambda: self.apartment_service.update_apartment(
                            apartment.id, after
                        ),
                    )
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _open_categories(self) -> None:
        CalendarCategoryDialog(self.category_service, self).exec()
        self.refresh()

    def _create_category_entry(self) -> None:
        apartments = self.apartment_service.list_apartments()
        categories = self.category_service.list_categories()
        if not apartments or not categories:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst eine Unterkunft und mindestens eine aktive Kategorie anlegen.",
            )
            return
        dialog = CategoryBlockDialog(apartments, categories, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            data = dialog.block_data()
            block = self.block_service.create_block(data)
            self.undo_manager.push_applied(
                CreateEntityCommand(
                    "Kalendereintrag angelegt",
                    lambda data=data: self.block_service.create_block(data),
                    self.block_service.delete_block,
                    block.id,
                )
            )
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Kalendereintrag nicht angelegt", str(error))
