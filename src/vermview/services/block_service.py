from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from vermview import __version__
from vermview.models import Apartment, ApartmentBlock, AuditEvent, CalendarCategory
from vermview.models.apartment_block import BLOCK_REASONS
from vermview.services.availability_service import ensure_block_available


@dataclass(frozen=True, slots=True)
class BlockData:
    apartment_id: int
    start_date: date
    end_date: date
    reason: str
    notes: str | None
    category_id: int | None = None


class BlockService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_blocks(self) -> list[ApartmentBlock]:
        with self._session_factory() as session:
            statement = (
                select(ApartmentBlock)
                .options(
                    selectinload(ApartmentBlock.apartment),
                    selectinload(ApartmentBlock.category),
                )
                .order_by(ApartmentBlock.start_date.desc(), ApartmentBlock.id.desc())
            )
            return list(session.scalars(statement))

    def get_block(self, block_id: int) -> ApartmentBlock | None:
        with self._session_factory() as session:
            return session.scalar(
                select(ApartmentBlock)
                .options(
                    selectinload(ApartmentBlock.apartment),
                    selectinload(ApartmentBlock.category),
                )
                .where(ApartmentBlock.id == block_id)
            )

    def create_block(self, data: BlockData) -> ApartmentBlock:
        with self._session_factory.begin() as session:
            self._validate(session, data)
            ensure_block_available(
                session,
                apartment_id=data.apartment_id,
                start_date=data.start_date,
                end_date=data.end_date,
            )
            block = ApartmentBlock(**asdict(data))
            session.add(block)
            session.flush()
            self._add_audit(
                session,
                action="created",
                block=block,
                summary=f"Sperrzeit für Unterkunft {data.apartment_id} angelegt",
                changes=asdict(data),
            )
            return block

    def update_block(self, block_id: int, data: BlockData) -> ApartmentBlock:
        with self._session_factory.begin() as session:
            block = session.get(ApartmentBlock, block_id)
            if block is None:
                raise LookupError("Die Sperrzeit wurde nicht gefunden.")
            self._validate(session, data, current=block)
            ensure_block_available(
                session,
                apartment_id=data.apartment_id,
                start_date=data.start_date,
                end_date=data.end_date,
                exclude_block_id=block_id,
            )
            before = {field: getattr(block, field) for field in asdict(data)}
            changes = {
                field: {"old": before[field], "new": value}
                for field, value in asdict(data).items()
                if before[field] != value
            }
            for field, value in asdict(data).items():
                setattr(block, field, value)
            if changes:
                self._add_audit(
                    session,
                    action="updated",
                    block=block,
                    summary=f"Sperrzeit für Unterkunft {data.apartment_id} geändert",
                    changes=changes,
                )
            return block

    def delete_block(self, block_id: int) -> None:
        with self._session_factory.begin() as session:
            block = session.get(ApartmentBlock, block_id)
            if block is None:
                raise LookupError("Die Sperrzeit wurde nicht gefunden.")
            snapshot = {
                "apartment_id": block.apartment_id,
                "start_date": block.start_date,
                "end_date": block.end_date,
                "reason": block.reason,
            }
            session.delete(block)
            session.add(
                AuditEvent(
                    category="block",
                    action="deleted",
                    entity_type="apartment_block",
                    entity_id=block_id,
                    summary=f"Sperrzeit für Unterkunft {block.apartment_id} gelöscht",
                    changes_json=json.dumps(snapshot, ensure_ascii=False, default=str),
                    app_version=__version__,
                )
            )

    @staticmethod
    def _validate(
        session: Session, data: BlockData, *, current: ApartmentBlock | None = None
    ) -> None:
        if data.start_date > data.end_date:
            raise ValueError("Das Ende der Sperrzeit darf nicht vor ihrem Beginn liegen.")
        if data.reason not in BLOCK_REASONS:
            raise ValueError("Bitte einen gültigen Grund für die Sperrzeit auswählen.")
        if data.category_id is not None:
            category = session.get(CalendarCategory, data.category_id)
            if category is None or not category.is_active:
                raise ValueError("Bitte eine aktive Kalenderkategorie auswählen.")
        apartment = session.get(Apartment, data.apartment_id)
        current_apartment_id = current.apartment_id if current is not None else None
        if apartment is None or (not apartment.is_active and apartment.id != current_apartment_id):
            raise ValueError("Bitte eine aktive Unterkunft auswählen.")

    @staticmethod
    def _add_audit(
        session: Session,
        *,
        action: str,
        block: ApartmentBlock,
        summary: str,
        changes: dict,
    ) -> None:
        session.add(
            AuditEvent(
                category="block",
                action=action,
                entity_type="apartment_block",
                entity_id=block.id,
                summary=summary,
                changes_json=json.dumps(changes, ensure_ascii=False, default=str),
                app_version=__version__,
            )
        )
