from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QStandardPaths


@dataclass(frozen=True, slots=True)
class AppPaths:
    root: Path
    data: Path
    documents: Path
    backups: Path
    logs: Path
    exports: Path

    @property
    def database(self) -> Path:
        return self.data / "vermview.db"

    def create(self) -> None:
        for directory in (
            self.root,
            self.data,
            self.documents,
            self.backups,
            self.logs,
            self.exports,
        ):
            directory.mkdir(parents=True, exist_ok=True)


def resolve_app_paths() -> AppPaths:
    override = os.environ.get("VERMVIEW_DATA_DIR")
    if override:
        root = Path(override).expanduser().resolve()
    else:
        documents = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        base = Path(documents) if documents else Path.home() / "Documents"
        root = base / "VermView"

    return AppPaths(
        root=root,
        data=root / "data",
        documents=root / "documents",
        backups=root / "backups",
        logs=root / "logs",
        exports=root / "exports",
    )

