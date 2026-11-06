from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate, QModelIndex, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import ApartmentBlock, Booking
from vermview.services.block_service import BlockService
from vermview.services.booking_service import BookingService
from vermview.services.customer_service import CustomerService
from vermview.services.occupancy_service import OccupancyService
from vermview.services.owner_service import OwnerService
from vermview.services.property_apartment_service import (
    ApartmentService,
    PropertyService,
    is_unassigned_owner,
    is_unassigned_property,
)
from vermview.ui.apartment_dialog import ApartmentDialog
from vermview.ui.availability_dialog import AvailabilityDialog
from vermview.ui.block_dialog import REASON_OPTIONS, BlockDialog
from vermview.ui.booking_dialog import DELETED_RESULT, BookingDialog
from vermview.ui.calendar_settings import (
    CalendarPreferences,
    CalendarSettingsDialog,
    load_calendar_preferences,
    save_calendar_preferences,
)
from vermview.ui.date_input import DateInput

REASON_LABELS = dict((value, label) for label, value in REASON_OPTIONS)
STATUS_LABELS = {
    "offer": "Angebot",
    "reserved": "Reservierung",
    "booked": "Buchung",
    "completed": "Abgeschlossen",
    "cancelled": "Storniert",
}
GERMAN_WEEKDAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
GERMAN_MONTHS = (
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
CALENDAR_PERIODS = (
    ("2 Wochen", 14),
    ("4 Wochen", 28),
    ("6 Wochen", 42),
    ("1 Jahr", 365),
    ("2 Jahre", 730),
    ("3 Jahre", 1095),
)
CALENDAR_SEGMENT_ROLE = Qt.ItemDataRole.UserRole + 1
CALENDAR_BASE_COLOR_ROLE = Qt.ItemDataRole.UserRole + 2
CALENDAR_BAR_COLOR_ROLE = Qt.ItemDataRole.UserRole + 3
CALENDAR_STATUS_ROLE = Qt.ItemDataRole.UserRole + 4
CALENDAR_BACKGROUND_COLORS_ROLE = Qt.ItemDataRole.UserRole + 5
CALENDAR_COLUMN_WIDTH = 54
CALENDAR_HALF_DAY_WIDTH = CALENDAR_COLUMN_WIDTH // 2


class CalendarHeader(QHeaderView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._dates: list[date] = []
        self._preferences = CalendarPreferences()

    def set_preferences(self, preferences: CalendarPreferences) -> None:
        self._preferences = preferences
        group_rows = sum(
            (
                preferences.show_week_numbers,
                preferences.show_months,
                preferences.show_years,
            )
        )
        self.setFixedHeight(48 + group_rows * 22)
        self.viewport().update()

    def set_dates(self, start: date, days: int) -> None:
        self._dates = [start + timedelta(days=offset) for offset in range(days)]
        self.viewport().update()

    def paintEvent(self, event) -> None:  # noqa: ANN001, N802
        painter = QPainter(self.viewport())
        painter.fillRect(self.viewport().rect(), QColor("#F7F9FC"))
        group_rows: list[tuple[object, object]] = []
        if self._preferences.show_years:
            group_rows.append((lambda value: value.year, lambda value: str(value.year)))
        if self._preferences.show_months:
            group_rows.append(
                (
                    lambda value: (value.year, value.month),
                    lambda value: GERMAN_MONTHS[value.month - 1],
                )
            )
        if self._preferences.show_week_numbers:
            group_rows.append(
                (
                    lambda value: value.isocalendar()[:2],
                    lambda value: f"KW {value.isocalendar().week}",
                )
            )
        for row, (key, label) in enumerate(group_rows):
            self._draw_groups(painter, row * 22, key, label)

        date_top = len(group_rows) * 22
        for day, value in enumerate(self._dates):
            first_section = day * 2
            x = self.sectionViewportPosition(first_section)
            width = self.sectionSize(first_section) + self.sectionSize(first_section + 1)
            if x + width < 0 or x > self.viewport().width():
                continue
            day_rect = QRectF(x, date_top, width, 48)
            background = QColor("#F7F9FC")
            if self._preferences.highlight_weekends and value.weekday() >= 5:
                background = QColor("#EEF2F7")
            if self._preferences.highlight_today and value == date.today():
                background = QColor("#DBEAFE")
            painter.fillRect(day_rect, background)
            painter.setPen(QPen(QColor("#D9E0EA"), 1))
            painter.drawLine(day_rect.right(), day_rect.top(), day_rect.right(), day_rect.bottom())
            painter.drawLine(
                day_rect.left(), day_rect.bottom(), day_rect.right(), day_rect.bottom()
            )
            painter.setPen(QColor("#172033"))
            painter.drawText(
                day_rect.adjusted(2, 2, -2, -2),
                Qt.AlignmentFlag.AlignCenter,
                f"{GERMAN_WEEKDAYS[value.weekday()]}\n{value:%d.%m.}",
            )

    def _draw_groups(self, painter: QPainter, y: int, key, label) -> None:  # noqa: ANN001
        start = 0
        while start < len(self._dates):
            end = start
            group_key = key(self._dates[start])
            while end + 1 < len(self._dates) and key(self._dates[end + 1]) == group_key:
                end += 1
            first_section = start * 2
            last_section = end * 2 + 1
            x = self.sectionViewportPosition(first_section)
            right = self.sectionViewportPosition(last_section) + self.sectionSize(last_section)
            group_rect = QRectF(x, y, right - x, 22)
            if group_rect.right() >= 0 and group_rect.left() <= self.viewport().width():
                painter.fillRect(group_rect, QColor("#EEF2F7"))
                painter.setPen(QPen(QColor("#CBD5E1"), 1))
                painter.drawRect(group_rect)
                painter.setPen(QColor("#334155"))
                painter.drawText(
                    group_rect.adjusted(3, 0, -3, 0),
                    Qt.AlignmentFlag.AlignCenter,
                    label(self._dates[start]),
                )
            start = end + 1


class CalendarBarDelegate(QStyledItemDelegate):
    """Draw bookings as continuous bars across the day columns."""

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        segment = index.data(CALENDAR_SEGMENT_ROLE)
        half_day_width = (
            option.widget.columnWidth(index.column())
            if isinstance(option.widget, QTableWidget)
            else CALENDAR_HALF_DAY_WIDTH
        )
        if not segment:
            super().paint(painter, option, index)
            self._draw_grid(
                painter,
                option.rect,
                start_column=index.column(),
                half_day_width=half_day_width,
            )
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        base = index.data(CALENDAR_BASE_COLOR_ROLE)
        bar = index.data(CALENDAR_BAR_COLOR_ROLE)
        status = index.data(CALENDAR_STATUS_ROLE)
        background_colors = index.data(CALENDAR_BACKGROUND_COLORS_ROLE)
        base_color = base if isinstance(base, QColor) else option.palette.base().color()
        bar_color = bar if isinstance(bar, QColor) else option.palette.highlight().color()
        if isinstance(background_colors, list) and background_colors:
            for offset, background in enumerate(background_colors):
                background_rect = QRectF(
                    option.rect.left() + offset * half_day_width,
                    option.rect.top(),
                    half_day_width,
                    option.rect.height(),
                )
                painter.fillRect(background_rect, background)
            base_color = background_colors[len(background_colors) // 2]
        else:
            painter.fillRect(option.rect, base_color)

        span = QRectF(option.rect)
        bar_rect = span.adjusted(0, 5, 0, -5)
        radius = bar_rect.height() / 2
        if segment == "single":
            bar_rect.setLeft(span.center().x() - half_day_width / 2)
            bar_rect.setRight(span.center().x() + half_day_width / 2)
        else:
            if segment not in {"arrival", "both"}:
                bar_rect.setLeft(span.left() - radius)
            if segment not in {"departure", "both"}:
                bar_rect.setRight(span.right() + radius)

        path = QPainterPath()
        path.addRoundedRect(bar_rect, radius, radius)
        painter.fillPath(path, bar_color)
        outline = QColor(bar_color)
        outline.setAlpha(220)
        outline_pen = QPen(outline, 1)
        if status == "offer":
            outline_pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(outline_pen)
        painter.drawPath(path)

        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        if text:
            visible_color = self._composite_color(bar_color, base_color)
            painter.setPen(
                QColor("#FFFFFF") if visible_color.lightness() < 145 else QColor("#172033")
            )
            painter.drawText(
                option.rect.adjusted(3, 0, -3, 0),
                Qt.AlignmentFlag.AlignCenter,
                text,
            )

        self._draw_grid(
            painter,
            option.rect,
            start_column=index.column(),
            half_day_width=half_day_width,
            bar_rect=QRectF(option.rect).adjusted(0, 5, 0, -5),
        )
        painter.restore()

    @staticmethod
    def _composite_color(foreground: QColor, background: QColor) -> QColor:
        alpha = foreground.alphaF()
        return QColor(
            round(background.red() + (foreground.red() - background.red()) * alpha),
            round(background.green() + (foreground.green() - background.green()) * alpha),
            round(background.blue() + (foreground.blue() - background.blue()) * alpha),
        )

    @staticmethod
    def _draw_grid(
        painter: QPainter,
        rect,
        *,
        start_column: int,
        half_day_width: int,
        bar_rect: QRectF | None = None,
    ) -> None:
        painter.save()
        painter.setPen(QPen(QColor("#D9E0EA"), 1))
        half_columns = max(1, round(rect.width() / half_day_width))
        for offset in range(1, half_columns + 1):
            if (start_column + offset) % 2:
                continue
            boundary = rect.left() + offset * half_day_width
            if bar_rect is None:
                painter.drawLine(boundary, rect.top(), boundary, rect.bottom())
            else:
                painter.drawLine(boundary, rect.top(), boundary, round(bar_rect.top()))
                painter.drawLine(boundary, round(bar_rect.bottom()), boundary, rect.bottom())
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
        painter.restore()


class OccupancyPage(QWidget):
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.occupancy_service = OccupancyService(session_factory)
        self.booking_service = BookingService(session_factory)
        self.block_service = BlockService(session_factory)
        self.apartment_service = ApartmentService(session_factory)
        self.owner_service = OwnerService(session_factory)
        self.property_service = PropertyService(session_factory)
        self.customer_service = CustomerService(session_factory)
        self.calendar_preferences = load_calendar_preferences()
        self._blocks: list[ApartmentBlock] = []
        self._calendar_start = date.today()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(12)
        layout.addWidget(QLabel("Belegung", objectName="PageTitle"))
        layout.addWidget(
            QLabel(
                "Verfügbarkeit prüfen, Reservierungen starten und Belegung überblicken",
                objectName="PageSubtitle",
            )
        )
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_calendar_tab(), "Kalender & Verfügbarkeit")
        self.tabs.addTab(self._build_blocks_tab(), "Sperrzeiten")
        layout.addWidget(self.tabs, 1)

    def _build_calendar_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        calendar_actions = QHBoxLayout()
        self.availability_button = QPushButton("Verfügbarkeit prüfen")
        self.availability_button.setProperty("primary", True)
        self.previous_button = QPushButton("‹ Zurück")
        self.today_button = QPushButton("Heute")
        self.next_button = QPushButton("Weiter ›")
        self.period = QComboBox()
        for label, days in CALENDAR_PERIODS:
            self.period.addItem(label, days)
        self.period.setCurrentIndex(1)
        self.period_label = QLabel()
        self.calendar_settings_button = QPushButton("⋯")
        self.calendar_settings_button.setFixedWidth(42)
        self.calendar_settings_button.setToolTip("Kalenderdarstellung einstellen")
        calendar_actions.addWidget(self.availability_button)
        calendar_actions.addSpacing(12)
        for widget in (self.previous_button, self.today_button, self.next_button):
            calendar_actions.addWidget(widget)
        calendar_actions.addWidget(QLabel("Ansicht:"))
        calendar_actions.addWidget(self.period)
        calendar_actions.addStretch(1)
        calendar_actions.addWidget(self.period_label)
        calendar_actions.addWidget(self.calendar_settings_button)
        layout.addLayout(calendar_actions)

        jump_actions = QHBoxLayout()
        jump_actions.addWidget(QLabel("Zu Tag oder Monat springen:"))
        self.jump_date = DateInput(QDate.currentDate())
        self.jump_date.setMaximumWidth(150)
        self.jump_button = QPushButton("Springen")
        jump_actions.addWidget(self.jump_date)
        jump_actions.addWidget(self.jump_button)
        jump_actions.addStretch(1)
        layout.addLayout(jump_actions)
        self.calendar_legend = QLabel(objectName="MutedText")
        layout.addWidget(self.calendar_legend)
        self._update_calendar_legend()

        self.accommodation_table = QTableWidget()
        self.accommodation_table.setColumnCount(1)
        self.accommodation_table.setHorizontalHeaderLabels(["Unterkunft"])
        self.accommodation_table.setFixedWidth(285)
        self.accommodation_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.accommodation_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.accommodation_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.accommodation_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.accommodation_table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.accommodation_table.verticalHeader().setVisible(False)
        self.accommodation_table.horizontalHeader().setStretchLastSection(True)
        self.accommodation_table.horizontalHeader().setFixedHeight(48)

        self.calendar = QTableWidget()
        self.calendar.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.calendar.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.calendar.verticalHeader().setVisible(False)
        self.calendar_header = CalendarHeader(self.calendar)
        self.calendar.setHorizontalHeader(self.calendar_header)
        self.calendar_header.set_preferences(self.calendar_preferences)
        self.accommodation_table.horizontalHeader().setFixedHeight(
            self.calendar_header.height()
        )
        self.calendar.setAlternatingRowColors(False)
        self.calendar.setShowGrid(False)
        self.calendar.setItemDelegate(CalendarBarDelegate(self.calendar))
        self.calendar.setWordWrap(False)
        self.calendar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.calendar.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.calendar.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        calendar_tables = QHBoxLayout()
        calendar_tables.setSpacing(0)
        accommodation_column = QVBoxLayout()
        accommodation_column.setContentsMargins(0, 0, 0, 0)
        accommodation_column.setSpacing(0)
        accommodation_column.addWidget(self.accommodation_table, 1)
        scrollbar_spacer = QWidget()
        scrollbar_spacer.setFixedHeight(self.calendar.horizontalScrollBar().sizeHint().height())
        accommodation_column.addWidget(scrollbar_spacer)
        calendar_tables.addLayout(accommodation_column)
        calendar_tables.addWidget(self.calendar, 1)
        layout.addLayout(calendar_tables, 1)

        self.availability_button.clicked.connect(self._open_availability)
        self.previous_button.clicked.connect(lambda: self._move_calendar(-1))
        self.today_button.clicked.connect(self._show_today)
        self.next_button.clicked.connect(lambda: self._move_calendar(1))
        self.period.currentIndexChanged.connect(self._refresh_calendar)
        self.jump_button.clicked.connect(self._jump_to_date)
        self.calendar_settings_button.clicked.connect(self._open_calendar_settings)
        self.calendar.itemDoubleClicked.connect(self._open_calendar_item)
        self.accommodation_table.itemDoubleClicked.connect(self._open_apartment)
        self.calendar.verticalScrollBar().valueChanged.connect(
            self.accommodation_table.verticalScrollBar().setValue
        )
        self.accommodation_table.verticalScrollBar().valueChanged.connect(
            self.calendar.verticalScrollBar().setValue
        )
        return tab

    def _build_blocks_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        self.block_search = QLineEdit()
        self.block_search.setPlaceholderText("Sperrzeit oder Unterkunft suchen …")
        self.block_search.setClearButtonEnabled(True)
        self.new_block_button = QPushButton("+ Neue Sperrzeit")
        self.new_block_button.setProperty("primary", True)
        self.edit_block_button = QPushButton("Bearbeiten")
        self.delete_block_button = QPushButton("Löschen")
        toolbar.addWidget(self.block_search, 1)
        toolbar.addWidget(self.edit_block_button)
        toolbar.addWidget(self.delete_block_button)
        toolbar.addWidget(self.new_block_button)
        layout.addLayout(toolbar)

        self.block_table = QTableWidget(0, 5)
        self.block_table.setHorizontalHeaderLabels(
            ["Unterkunft", "Beginn", "Ende", "Grund", "Notiz"]
        )
        self.block_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.block_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.block_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.block_table.setAlternatingRowColors(True)
        self.block_table.verticalHeader().setVisible(False)
        header = self.block_table.horizontalHeader()
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (0, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.block_table, 1)
        self.block_empty_label = QLabel("Noch keine Sperrzeiten vorhanden.")
        self.block_empty_label.setObjectName("MutedText")
        self.block_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.block_empty_label)
        self.block_search.textChanged.connect(self._apply_block_filter)
        self.new_block_button.clicked.connect(self._create_block)
        self.edit_block_button.clicked.connect(self._edit_block)
        self.delete_block_button.clicked.connect(self._delete_block)
        self.block_table.itemDoubleClicked.connect(lambda _item: self._edit_block())
        self.block_table.itemSelectionChanged.connect(self._update_block_actions)
        return tab

    def refresh(self) -> None:
        self._refresh_calendar()
        self._refresh_blocks()

    def _open_availability(self) -> None:
        dialog = AvailabilityDialog(self.session_factory, self)
        dialog.reservation_created.connect(self._show_created_reservation)
        dialog.exec()

    def _show_created_reservation(self, booking: Booking) -> None:
        self._calendar_start = booking.arrival_date - timedelta(days=3)
        self._refresh_calendar()

    def _calendar_days(self) -> int:
        return int(self.period.currentData() or 28)

    def _move_calendar(self, direction: int) -> None:
        self._calendar_start += timedelta(days=direction * 7)
        self.jump_date.setDate(
            QDate(
                self._calendar_start.year,
                self._calendar_start.month,
                self._calendar_start.day,
            )
        )
        self._refresh_calendar()

    def _show_today(self) -> None:
        self._calendar_start = date.today()
        self.jump_date.setDate(QDate.currentDate())
        self._refresh_calendar()

    def _jump_to_date(self) -> None:
        if not self.jump_date.date().isValid():
            QMessageBox.warning(self, "Datum prüfen", "Bitte ein Datum als TT.MM.JJJJ eingeben.")
            return
        self._calendar_start = self.jump_date.date().toPython()
        self._refresh_calendar()

    def _open_calendar_settings(self) -> None:
        dialog = CalendarSettingsDialog(self.calendar_preferences, self)
        if dialog.exec() != CalendarSettingsDialog.DialogCode.Accepted:
            return
        self.calendar_preferences = dialog.preferences()
        save_calendar_preferences(self.calendar_preferences)
        self.calendar_header.set_preferences(self.calendar_preferences)
        self.accommodation_table.horizontalHeader().setFixedHeight(
            self.calendar_header.height()
        )
        self._update_calendar_legend()
        self._refresh_calendar()

    def _update_calendar_legend(self) -> None:
        preferences = self.calendar_preferences
        self.calendar_legend.setText(
            f"Angebot {preferences.offer_transparency} % transparent und gestrichelt · "
            f"Reservierung {preferences.reservation_transparency} % transparent · "
            f"Buchung deckend · Abgeschlossen {preferences.completed_transparency} % "
            "transparent und grau · Sperre grau"
        )

    def _refresh_calendar(self) -> None:
        days = self._calendar_days()
        end = self._calendar_start + timedelta(days=days - 1)
        data = self.occupancy_service.calendar_data(start_date=self._calendar_start, end_date=end)
        year_label = (
            str(self._calendar_start.year)
            if self._calendar_start.year == end.year
            else f"{self._calendar_start.year}–{end.year}"
        )
        self.period_label.setText(
            f"Jahr {year_label} · {self._calendar_start:%d.%m.%Y} – {end:%d.%m.%Y}"
        )
        self.accommodation_table.clearContents()
        self.accommodation_table.setRowCount(len(data.apartments))
        self.calendar.clearSpans()
        self.calendar.clear()
        self.calendar.setRowCount(len(data.apartments))
        self.calendar.setColumnCount(days * 2)
        self.calendar.setHorizontalHeaderLabels([""] * (days * 2))
        self.calendar_header.set_dates(self._calendar_start, days)
        half_day_width = self.calendar_preferences.day_width // 2
        for column in range(days * 2):
            self.calendar.setColumnWidth(column, half_day_width)
        rows = {item.id: row for row, item in enumerate(data.apartments)}
        for row, apartment in enumerate(data.apartments):
            label = QTableWidgetItem(
                f"{apartment.code} – {apartment.name}  ·  max. {apartment.max_guests}"
            )
            label.setData(Qt.ItemDataRole.UserRole, ("apartment", apartment.id))
            color = QColor(apartment.color)
            label.setBackground(color)
            label.setForeground(QColor("#FFFFFF") if color.lightness() < 145 else QColor("#172033"))
            self.accommodation_table.setItem(row, 0, label)
            self.accommodation_table.setRowHeight(row, 28)
            self.calendar.setRowHeight(row, 28)
            row_color = self._calendar_row_color(color)
            for day in range(days):
                cell_date = self._calendar_start + timedelta(days=day)
                for half in range(2):
                    item = QTableWidgetItem()
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        ("empty", apartment.id, cell_date),
                    )
                    item.setBackground(self._calendar_cell_color(row_color, cell_date))
                    self.calendar.setItem(row, day * 2 + half, item)
        for booking in data.bookings:
            display_status = self._display_status(booking)
            if (
                booking.status != "cancelled"
                and booking.apartment_id in rows
                and not (
                    self.calendar_preferences.hide_completed
                    and display_status == "completed"
                )
            ):
                self._paint_booking(rows[booking.apartment_id], booking, days)
        for block in data.blocks:
            if block.apartment_id in rows:
                self._paint_block(rows[block.apartment_id], block, days)

    @staticmethod
    def _calendar_row_color(color: QColor) -> QColor:
        opacity = 0.2
        return QColor(
            round(255 + (color.red() - 255) * opacity),
            round(255 + (color.green() - 255) * opacity),
            round(255 + (color.blue() - 255) * opacity),
        )

    def _calendar_cell_color(self, row_color: QColor, cell_date: date) -> QColor:
        color = QColor(row_color)
        if self.calendar_preferences.highlight_weekends and cell_date.weekday() >= 5:
            color = self._blend_colors(color, QColor("#E2E8F0"), 0.35)
        if self.calendar_preferences.highlight_today and cell_date == date.today():
            color = self._blend_colors(color, QColor("#93C5FD"), 0.45)
        return color

    @staticmethod
    def _blend_colors(base: QColor, overlay: QColor, opacity: float) -> QColor:
        return QColor(
            round(base.red() + (overlay.red() - base.red()) * opacity),
            round(base.green() + (overlay.green() - base.green()) * opacity),
            round(base.blue() + (overlay.blue() - base.blue()) * opacity),
        )

    @staticmethod
    def _display_status(booking: Booking) -> str:
        if booking.status == "booked" and booking.departure_date < date.today():
            return "completed"
        return booking.status

    def _paint_booking(self, row: int, booking: Booking, days: int) -> None:
        start = max(booking.arrival_date, self._calendar_start)
        end = min(booking.departure_date, self._calendar_start + timedelta(days=days - 1))
        color = QColor(booking.apartment.color)
        display_status = self._display_status(booking)
        if display_status == "offer":
            color.setAlphaF(1 - self.calendar_preferences.offer_transparency / 100)
        elif display_status == "reserved":
            color.setAlphaF(1 - self.calendar_preferences.reservation_transparency / 100)
        elif display_status == "completed":
            color = QColor("#64748B")
            color.setAlphaF(1 - self.calendar_preferences.completed_transparency / 100)
        tooltip = (
            f"{booking.booking_number} · {STATUS_LABELS.get(booking.status, booking.status)}\n"
            f"{booking.customer.display_name}\n"
            f"{booking.arrival_date:%d.%m.%Y} – {booking.departure_date:%d.%m.%Y}"
        )
        starts_here = start == booking.arrival_date
        ends_here = end == booking.departure_date
        start_day = (start - self._calendar_start).days
        end_day = (end - self._calendar_start).days
        if starts_here and ends_here and start == end:
            start_column = start_day * 2
            end_column = start_column + 1
            segment = "single"
        else:
            start_column = start_day * 2 + (1 if starts_here else 0)
            end_column = end_day * 2 + (0 if ends_here else 1)
            if starts_here and ends_here:
                segment = "both"
            elif starts_here:
                segment = "arrival"
            elif ends_here:
                segment = "departure"
            else:
                segment = "full"
        column_count = end_column - start_column + 1

        item = QTableWidgetItem(booking.booking_number)
        item.setData(Qt.ItemDataRole.UserRole, ("booking", booking.id))
        item.setToolTip(tooltip)
        item.setData(CALENDAR_SEGMENT_ROLE, segment)
        item.setData(
            CALENDAR_BASE_COLOR_ROLE,
            self._calendar_row_color(QColor(booking.apartment.color)),
        )
        item.setData(CALENDAR_BAR_COLOR_ROLE, color)
        item.setData(CALENDAR_STATUS_ROLE, display_status)
        background_colors = []
        for column in range(start_column, end_column + 1):
            cell_date = self._calendar_start + timedelta(days=column // 2)
            background_colors.append(
                self._calendar_cell_color(
                    self._calendar_row_color(QColor(booking.apartment.color)),
                    cell_date,
                )
            )
        item.setData(CALENDAR_BACKGROUND_COLORS_ROLE, background_colors)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.calendar.setItem(row, start_column, item)
        if column_count > 1:
            self.calendar.setSpan(row, start_column, 1, column_count)

    def _paint_block(self, row: int, block: ApartmentBlock, days: int) -> None:
        start = max(block.start_date, self._calendar_start)
        end = min(block.end_date, self._calendar_start + timedelta(days=days - 1))
        start_column = (start - self._calendar_start).days * 2
        column_count = ((end - start).days + 1) * 2
        item = QTableWidgetItem("Sperre")
        item.setData(Qt.ItemDataRole.UserRole, ("block", block.id))
        item.setToolTip(
            f"Sperrzeit · {REASON_LABELS.get(block.reason, block.reason)}\n"
            f"{block.start_date:%d.%m.%Y} – {block.end_date:%d.%m.%Y}"
        )
        item.setBackground(QColor("#CBD5E1"))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.calendar.setItem(row, start_column, item)
        if column_count > 1:
            self.calendar.setSpan(row, start_column, 1, column_count)

    def _open_calendar_item(self, item: QTableWidgetItem) -> None:
        item_data = item.data(Qt.ItemDataRole.UserRole)
        if not item_data:
            return
        if item_data[0] == "empty":
            self._create_booking_from_calendar(item_data[1], item_data[2])
            return
        if item_data[0] != "booking":
            return
        booking = self.booking_service.get_booking(item_data[1])
        if booking is None:
            self._refresh_calendar()
            return
        apartments = self.apartment_service.list_apartments()
        customers = self.customer_service.list_customers()
        if all(entry.id != booking.apartment.id for entry in apartments):
            apartments.append(booking.apartment)
        if all(entry.id != booking.customer.id for entry in customers):
            customers.append(booking.customer)
        dialog = BookingDialog(self.session_factory, apartments, customers, booking, self)
        result = dialog.exec()
        if result == DELETED_RESULT:
            self._refresh_calendar()
        elif result == BookingDialog.DialogCode.Accepted:
            try:
                self.booking_service.update_booking(booking.id, dialog.booking_data())
                self._refresh_calendar()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _open_apartment(self, item: QTableWidgetItem) -> None:
        item_data = item.data(Qt.ItemDataRole.UserRole)
        if not item_data or item_data[0] != "apartment":
            return
        apartment_id = item_data[1]
        apartment = self.apartment_service.get_apartment(apartment_id)
        if apartment is None:
            QMessageBox.warning(self, "Nicht gefunden", "Die Unterkunft existiert nicht mehr.")
            self._refresh_calendar()
            return

        owners = self.owner_service.list_owners()
        properties = self.property_service.list_properties()
        if not is_unassigned_owner(apartment.owner) and all(
            owner.id != apartment.owner.id for owner in owners
        ):
            owners.append(apartment.owner)
        if not is_unassigned_property(apartment.property) and all(
            property_item.id != apartment.property.id for property_item in properties
        ):
            properties.append(apartment.property)

        dialog = ApartmentDialog(
            self.session_factory,
            owners,
            properties,
            apartment,
            self,
        )
        if dialog.exec() == ApartmentDialog.DialogCode.Accepted:
            try:
                self.apartment_service.update_apartment(
                    apartment_id, dialog.apartment_data()
                )
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _create_booking_from_calendar(self, apartment_id: int, arrival_date: date) -> None:
        apartments = self.apartment_service.list_apartments()
        customers = self.customer_service.list_customers()
        if not apartments or not customers:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine aktive Unterkunft und einen aktiven Kunden anlegen.",
            )
            return
        dialog = BookingDialog(
            self.session_factory,
            apartments,
            customers,
            parent=self,
            initial_apartment_id=apartment_id,
            initial_arrival_date=arrival_date,
            initial_departure_date=arrival_date + timedelta(days=1),
        )
        if dialog.exec() == BookingDialog.DialogCode.Accepted:
            try:
                self.booking_service.create_booking(dialog.booking_data())
                self._refresh_calendar()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _refresh_blocks(self) -> None:
        self._blocks = self.block_service.list_blocks()
        self.block_table.setRowCount(len(self._blocks))
        for row, block in enumerate(self._blocks):
            values = (
                f"{block.apartment.code} – {block.apartment.name}",
                block.start_date.strftime("%d.%m.%Y"),
                block.end_date.strftime("%d.%m.%Y"),
                REASON_LABELS.get(block.reason, block.reason),
                block.notes or "",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, block.id)
                self.block_table.setItem(row, column, item)
        self._apply_block_filter()
        self._update_block_actions()

    def _apply_block_filter(self) -> None:
        needle = self.block_search.text().strip().casefold()
        visible_rows = 0
        for row, block in enumerate(self._blocks):
            haystack = " ".join(
                (
                    block.apartment.code,
                    block.apartment.name,
                    REASON_LABELS.get(block.reason, block.reason),
                    block.notes or "",
                )
            ).casefold()
            hidden = bool(needle and needle not in haystack)
            self.block_table.setRowHidden(row, hidden)
            if not hidden:
                visible_rows += 1
        self.block_empty_label.setVisible(visible_rows == 0)

    def _selected_block_id(self) -> int | None:
        row = self.block_table.currentRow()
        item = self.block_table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _update_block_actions(self) -> None:
        selected = self._selected_block_id() is not None
        self.edit_block_button.setEnabled(selected)
        self.delete_block_button.setEnabled(selected)

    def _create_block(self) -> None:
        apartments = self.apartment_service.list_apartments()
        if not apartments:
            QMessageBox.information(
                self,
                "Stammdaten fehlen",
                "Bitte zuerst mindestens eine aktive Unterkunft anlegen.",
            )
            return
        dialog = BlockDialog(apartments, parent=self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.block_service.create_block(dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _edit_block(self) -> None:
        block_id = self._selected_block_id()
        if block_id is None:
            return
        block = self.block_service.get_block(block_id)
        if block is None:
            QMessageBox.warning(self, "Nicht gefunden", "Die Sperrzeit existiert nicht mehr.")
            self.refresh()
            return
        apartments = self.apartment_service.list_apartments()
        if all(item.id != block.apartment.id for item in apartments):
            apartments.append(block.apartment)
        dialog = BlockDialog(apartments, block, self)
        if dialog.exec() == BlockDialog.DialogCode.Accepted:
            try:
                self.block_service.update_block(block_id, dialog.block_data())
                self.refresh()
            except Exception as error:
                QMessageBox.critical(self, "Speichern fehlgeschlagen", str(error))

    def _delete_block(self) -> None:
        block_id = self._selected_block_id()
        if block_id is None:
            return
        if (
            QMessageBox.question(
                self, "Sperrzeit löschen", "Soll die ausgewählte Sperrzeit gelöscht werden?"
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.block_service.delete_block(block_id)
            self.refresh()
        except Exception as error:
            QMessageBox.critical(self, "Löschen fehlgeschlagen", str(error))
