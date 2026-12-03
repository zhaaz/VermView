from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from vermview.services.booking_service import BookingData, BookingService


@dataclass(slots=True)
class CreateBookingCommand:
    service: BookingService
    data: BookingData
    booking_id: int
    booking_number: str
    description: str

    def undo(self) -> None:
        self.service.delete_booking(self.booking_id)

    def redo(self) -> None:
        self.service.restore_created_booking(
            self.booking_id, self.booking_number, self.data
        )


@dataclass(slots=True)
class UpdateBookingCommand:
    service: BookingService
    booking_id: int
    before: BookingData
    after: BookingData
    description: str

    def undo(self) -> None:
        self.service.restore_booking(self.booking_id, self.before)

    def redo(self) -> None:
        self.service.restore_booking(self.booking_id, self.after)


@dataclass(slots=True)
class SplitBookingCommand:
    service: BookingService
    first_booking_id: int
    second_booking_id: int
    original_data: BookingData
    original_split_group: str | None
    split_date: date
    second_apartment_id: int
    description: str

    def undo(self) -> None:
        self.service.merge_split_booking(
            self.first_booking_id,
            self.second_booking_id,
            original_data=self.original_data,
            original_split_group=self.original_split_group,
        )

    def redo(self) -> None:
        _first, second = self.service.split_booking(
            self.first_booking_id,
            split_date=self.split_date,
            second_apartment_id=self.second_apartment_id,
        )
        self.second_booking_id = second.id
