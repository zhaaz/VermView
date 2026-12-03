from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from vermview.models import CalendarCategory


@dataclass(frozen=True, slots=True)
class CalendarCategoryData:
    name: str
    color: str
    symbol: str | None
    blocks_availability: bool = True
    is_active: bool = True


class CalendarCategoryService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_categories(self, *, include_inactive: bool = False) -> list[CalendarCategory]:
        with self._session_factory() as session:
            statement = select(CalendarCategory)
            if not include_inactive:
                statement = statement.where(CalendarCategory.is_active.is_(True))
            return list(
                session.scalars(
                    statement.order_by(CalendarCategory.sort_order, CalendarCategory.name)
                )
            )

    def create_category(self, data: CalendarCategoryData) -> CalendarCategory:
        self._validate(data)
        with self._session_factory.begin() as session:
            self._ensure_unique(session, data.name)
            highest = session.scalar(
                select(CalendarCategory.sort_order)
                .order_by(CalendarCategory.sort_order.desc())
                .limit(1)
            )
            category = CalendarCategory(
                **asdict(data), is_system=False, sort_order=(highest or 0) + 1
            )
            session.add(category)
            session.flush()
            return category

    def update_category(self, category_id: int, data: CalendarCategoryData) -> CalendarCategory:
        self._validate(data)
        with self._session_factory.begin() as session:
            category = session.get(CalendarCategory, category_id)
            if category is None:
                raise LookupError("Die Kalenderkategorie wurde nicht gefunden.")
            self._ensure_unique(session, data.name, exclude_id=category_id)
            for field, value in asdict(data).items():
                setattr(category, field, value)
            return category

    def deactivate_category(self, category_id: int) -> None:
        with self._session_factory.begin() as session:
            category = session.get(CalendarCategory, category_id)
            if category is None:
                raise LookupError("Die Kalenderkategorie wurde nicht gefunden.")
            category.is_active = False

    @staticmethod
    def _validate(data: CalendarCategoryData) -> None:
        if not data.name.strip():
            raise ValueError("Bitte eine Bezeichnung eingeben.")
        if len(data.color) != 7 or not data.color.startswith("#"):
            raise ValueError("Bitte eine gültige Farbe auswählen.")

    @staticmethod
    def _ensure_unique(
        session: Session, name: str, *, exclude_id: int | None = None
    ) -> None:
        statement = select(CalendarCategory.id).where(CalendarCategory.name == name.strip())
        if exclude_id is not None:
            statement = statement.where(CalendarCategory.id != exclude_id)
        if session.scalar(statement.limit(1)) is not None:
            raise ValueError("Diese Kalenderkategorie ist bereits vorhanden.")
