from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, fields
from typing import Any, Protocol

from PySide6.QtCore import QObject, Signal


class UndoCommand(Protocol):
    description: str

    def undo(self) -> None: ...

    def redo(self) -> None: ...


@dataclass(slots=True)
class CallbackCommand:
    description: str
    undo_callback: Callable[[], None]
    redo_callback: Callable[[], None]

    def undo(self) -> None:
        self.undo_callback()

    def redo(self) -> None:
        self.redo_callback()


@dataclass(slots=True)
class CreateEntityCommand:
    description: str
    create_callback: Callable[[], Any]
    delete_callback: Callable[[int], None]
    entity_id: int

    def undo(self) -> None:
        self.delete_callback(self.entity_id)

    def redo(self) -> None:
        self.entity_id = self.create_callback().id


def data_from_model[DataType](data_type: type[DataType], model: object) -> DataType:
    return data_type(
        **{field.name: getattr(model, field.name) for field in fields(data_type)}
    )


class UndoManager(QObject):
    state_changed = Signal()
    notification = Signal(str)
    failed = Signal(str, str)

    def __init__(self, parent: QObject | None = None, *, limit: int = 100) -> None:
        super().__init__(parent)
        self._limit = limit
        self._undo_stack: list[UndoCommand] = []
        self._redo_stack: list[UndoCommand] = []
        self._executing = False

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack) and not self._executing

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack) and not self._executing

    @property
    def undo_text(self) -> str:
        return self._undo_stack[-1].description if self._undo_stack else ""

    @property
    def redo_text(self) -> str:
        return self._redo_stack[-1].description if self._redo_stack else ""

    def push_applied(self, command: UndoCommand) -> None:
        if self._executing:
            return
        self._undo_stack.append(command)
        if len(self._undo_stack) > self._limit:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self.notification.emit(command.description)
        self.state_changed.emit()

    def undo(self) -> bool:
        if not self.can_undo:
            return False
        command = self._undo_stack.pop()
        self._executing = True
        try:
            command.undo()
        except Exception as error:
            self._undo_stack.append(command)
            self._executing = False
            self.failed.emit("Rückgängig nicht möglich", str(error))
            self.state_changed.emit()
            return False
        self._executing = False
        self._redo_stack.append(command)
        self.notification.emit(f"Rückgängig: {command.description}")
        self.state_changed.emit()
        return True

    def redo(self) -> bool:
        if not self.can_redo:
            return False
        command = self._redo_stack.pop()
        self._executing = True
        try:
            command.redo()
        except Exception as error:
            self._redo_stack.append(command)
            self._executing = False
            self.failed.emit("Wiederholen nicht möglich", str(error))
            self.state_changed.emit()
            return False
        self._executing = False
        self._undo_stack.append(command)
        self.notification.emit(f"Wiederholt: {command.description}")
        self.state_changed.emit()
        return True

