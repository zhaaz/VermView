from __future__ import annotations

import os
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths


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


def default_data_root() -> Path:
    override = os.environ.get("VERMVIEW_DATA_DIR")
    if override:
        root = Path(override).expanduser().resolve()
    else:
        documents = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        base = Path(documents) if documents else Path.home() / "Documents"
        root = base / "VermView"

    return root


def _profile_key() -> str:
    profile = str(default_data_root().resolve()).encode('utf-8')
    return 'data_root/' + sha256(profile).hexdigest()


def activate_data_root(root: Path) -> None:
    settings = QSettings()
    settings.setValue(_profile_key(), str(root.resolve()))
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise OSError('Der neue Datenordner konnte nicht als Startordner gespeichert werden.')


def resolve_app_paths() -> AppPaths:
    default = default_data_root()
    root = Path(QSettings().value(_profile_key(), str(default), type=str))
    if root != default and not (root / 'data' / 'vermview.db').is_file():
        raise FileNotFoundError(f'Der ausgewählte Datenbestand ist nicht erreichbar: {root}')
    return AppPaths(
        root=root,
        data=root / "data",
        documents=root / "documents",
        backups=root / "backups",
        logs=root / "logs",
        exports=root / "exports",
    )

